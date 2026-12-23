from pathlib import Path
import tempfile,hashlib,zipfile,subprocess,sys
D=Path(__file__).resolve().parent
A=D.parent
P=D.parents[2]
target=D.parents[4]/'LectureQuiz-typed-relations-ru.zip'
files=[P/name for name in ['requirements-mlx.txt','generate.py','inference.py']]
files+=[A.parent/name for name in ['review.json','run/items.json']]
files+=[A/name for name in ['graph_auto.py','aliases.py','lecture.py','extract.py','pages.json','run/auto.json','run/summary.json','run/graph.json','run/pools.json','run/ranking.json','run/embeddings.json','quotes.json','sources.json','transfer.tsv','audit.json','sample.json']]
files+=list(D.glob('*.py'))
files+=[D/name for name in ['README.md','example.json','audit.json','extra.tsv']]
files+=[p for p in (D/'run').iterdir() if p.suffix in {'.json','.jsonl','.html','.tsv'} and not p.name.startswith('expert-')]
with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED) as z:
    for p in sorted(files):z.write(p,'pipeline/'+p.relative_to(P).as_posix())
with tempfile.TemporaryDirectory() as tmp:
    with zipfile.ZipFile(target) as z:z.extractall(tmp)
    base=Path(tmp)/'pipeline/distractors/auto_graph/typed'
    subprocess.run([sys.executable,'replay.py'],cwd=base,check=True)
    for name in ['typed.json','results.json','summary.json','scores.tsv','index.html','blind.html','pairs.json']:
        assert (base/'run'/name).read_bytes()==(D/'run'/name).read_bytes(),name
print(target, target.stat().st_size, hashlib.sha256(target.read_bytes()).hexdigest())
