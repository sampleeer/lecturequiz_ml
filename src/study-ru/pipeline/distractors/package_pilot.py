from pathlib import Path
import tempfile,hashlib,zipfile,subprocess,sys
D=Path(__file__).resolve().parent
P=D.parent
target=D.parents[2]/'LectureQuiz-distractors-ru.zip'
files=[P/name for name in ['slides.json','sources.json','requirements-mlx.txt','generate.py','inference.py']]
files+=[p for p in D.glob('*.py') if p.name!='show.py']
files+=[D/name for name in ['README.md','graph.tsv','items.tsv','review.json']]
files+=[p for p in (D/'run').iterdir() if p.suffix in {'.json','.jsonl','.html','.tsv'} and not p.name.startswith('reviewer-')]
with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED) as z:
    for p in sorted(files):z.write(p,'pipeline/'+p.relative_to(P).as_posix())
with tempfile.TemporaryDirectory() as tmp:
    with zipfile.ZipFile(target) as z:z.extractall(tmp)
    base=Path(tmp)/'pipeline/distractors'
    subprocess.run([sys.executable,'replay.py'],cwd=base,check=True)
    for name in ['results.json','summary.json','scores.tsv','index.html','blind.html','ablations.json']:
        assert (base/'run'/name).read_bytes()==(D/'run'/name).read_bytes(),name
print(target, target.stat().st_size, hashlib.sha256(target.read_bytes()).hexdigest())
