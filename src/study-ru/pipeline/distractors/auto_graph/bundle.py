from pathlib import Path
import tempfile,hashlib,zipfile,subprocess,sys
D=Path(__file__).resolve().parent
P=D.parents[1]
target=D.parents[3]/'LectureQuiz-auto-graph-ru.zip'
files=[P/name for name in ['slides.json','sources.json','requirements-mlx.txt','generate.py','inference.py']]
files+=[D.parent/name for name in ['items.tsv','experiment.py','review.json','run/E0.json','run/E1.json','run/E3.json','run/results.json']]
files+=list(D.glob('*.py'))
files+=[D/name for name in ['README.md','findings.md','methods.md','transfer.tsv','pages.json','quotes.json','sources.json','sample.json','audit.json','extra.tsv']]
files+=[p for p in (D/'run').iterdir() if p.suffix in {'.json','.jsonl','.html','.tsv'} and not p.name.startswith('expert-')]
with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED) as z:
    for p in sorted(files):z.write(p,'pipeline/'+p.relative_to(P).as_posix())
with tempfile.TemporaryDirectory() as tmp:
    with zipfile.ZipFile(target) as z:z.extractall(tmp)
    base=Path(tmp)/'pipeline/distractors/auto_graph'
    subprocess.run([sys.executable,'replay.py'],cwd=base,check=True)
    for name in ['graph.json','auto.json','results.json','summary.json','scores.tsv','index.html','blind.html','pairs.json']:
        assert (base/'run'/name).read_bytes()==(D/'run'/name).read_bytes(),name
print(target, target.stat().st_size, hashlib.sha256(target.read_bytes()).hexdigest())
