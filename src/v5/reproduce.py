"""Recompute the release using frozen inputs. No GPU, credentials or network needed."""
from publish import *
import tempfile,hashlib,os
def verify():
    os.chdir(ROOT)
    if not __debug__:raise SystemExit('Запустите без -O для проверки утверждений')
    if Path('SHA256SUMS').exists():
        for line in Path('SHA256SUMS').read_text().splitlines():
            sig,f=line.split('  ',1)
            assert Path(f).is_file() and hashlib.sha256(Path(f).read_bytes()).hexdigest()==sig, f
    with tempfile.TemporaryDirectory() as work:
        path=Path(work)
        stats=emit(path)
        for f in path.iterdir():assert f.read_bytes()==Path(f.name).read_bytes(),f.name
        print('Reproduction OK:',len(list(path.iterdir())),'files identical')
    subprocess.run(['node','check.js'],check=True)
    for f in sorted(Path('.').glob('??-*-42.json')):subprocess.run(['node','quiz.js','--verify',f.name],check=True)
    with tempfile.TemporaryDirectory() as work:
        run=Path(work)/'raw'
        args=[sys.executable,'live.py','Николенко, лекция 1, 10 вопросов, вариант 42','--out',str(run)]
        subprocess.run(args,check=True)
        a=(run/'quiz.json').read_bytes()
        subprocess.run(args,check=True)
        assert a==(run/'quiz.json').read_bytes()
    print('Replay OK')
if __name__=='__main__':verify()
