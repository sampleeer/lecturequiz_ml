import json,sys
from pathlib import Path
forms=[json.loads(Path(p).read_text()) for p in sys.argv[1:]]
def read(name):return json.loads(Path(name+'.json').read_text())
key=read('blind_key')
if not forms or len({f['reviewer'].strip() for f in forms})!=len(forms):sys.exit('Передайте файлы разных рецензентов')
for f in forms:
    assert f['id']==read('review_id') and len(f['answers'])==len(key)
    for r,a in zip(key,f['answers']):
        assert r['id']==a['id'] and a['choice'] in range(7)
results={}
for i,r in enumerate(key):
    replies=[f['answers'][i] for f in forms]
    results[r['id']]=dict(source=r['source_id'],question=r['question'],answers=replies,
        accepted=all(a['choice']==r['correct'] and not a['note'].strip() for a in replies))
print(json.dumps(dict(total=len(key),accepted=sum(r['accepted'] for r in results.values()),items=results),ensure_ascii=False,indent=2))
