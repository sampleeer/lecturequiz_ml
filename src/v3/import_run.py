import json,zipfile,hashlib
from pathlib import Path
from prepare import task
def read(f):return json.loads(Path(f+'.json').read_text())
tasks,cards=read('tasks'),read('cards')
z=zipfile.ZipFile('lecture_v3.zip')
assert z.testzip() is None
root=Path('run');root.mkdir(exist_ok=True)
for f in ['metrics','history','meta','base','selected','retrieval','scores']:
 (root/(f+'.json')).write_bytes(z.read(f+'.json'))
assert read('run/meta')['sha256']==hashlib.sha256(json.dumps([tasks,cards],sort_keys=True).encode()).hexdigest()
idx={c['id']:c for c in read('run/retrieval')}
for model in ['base','selected']:
 rows=read('run/'+model)
 assert len(rows)==len(set((r['id'],r['source']) for r in rows))==30
 for r in rows:
  c=idx[r['id']]
  assert c['split']=='test'
  k=dict(oracle=c['id'],none=None,hybrid=c['hybrid'][0])[r['source']]
  assert k==r['page_id'] and r['prompt']==task(c,idx[k]['quote'] if k else '')
print('OK')
