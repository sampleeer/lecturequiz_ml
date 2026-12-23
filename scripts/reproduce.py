"""Offline checks. Replay frozen responses in a temporary directory, never overwrite the originals."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
def load_experiments():
    for path in sorted((ROOT / "experiments").glob("*/experiment.json")):
        spec = json.loads(path.read_text(encoding="utf-8"))
        yield (path.parent.name, spec["directory"], spec["outputs"], spec["commands"])


EXPERIMENTS = list(load_experiments())
if len(EXPERIMENTS) != 6:
    raise RuntimeError("Expected six experiment manifests")


def run(cwd, args):
    p = subprocess.run([sys.executable, *args.split()], cwd=cwd, text=True, capture_output=True)
    if p.returncode:
        print(p.stdout[-800:], p.stderr[-1300:], file=sys.stderr)
        p.check_returncode()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('experiment', nargs='?', choices=['all'] + [str(i) for i in range(1,7)], default='all')
    parser.add_argument('--tests-only', action='store_true')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / 'study-ru'
        shutil.copytree(ROOT / 'src/study-ru', base)
        for i, (name, folder, outputs, commands) in enumerate(EXPERIMENTS,1):
            if args.experiment not in ('all', str(i)):
                continue
            print(name, flush=True)
            work = base / folder
            run(work, '-m unittest discover')
            if args.tests_only:
                continue
            for path in outputs:
                (work / path).unlink(missing_ok=True)
            for cmd in commands:
                run(work, cmd)
            for path in outputs:
                actual = json.loads((work / path).read_text(encoding='utf-8'))
                expected = json.loads((ROOT / 'results' / name / Path(path).name).read_text(encoding='utf-8'))
                if actual != expected:
                    raise ValueError(f'{name}: mismatch in {path}')
            print('  OK', ', '.join(outputs))

if __name__ == '__main__':
    main()
