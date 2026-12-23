import sys,json,hashlib,zipfile,tempfile,math,random
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path('../v6').resolve()))
import experiment as old
def read(name):return json.loads(Path(name).read_text())
def save(name,x):Path(name).write_text(json.dumps(x,ensure_ascii=False,indent=2))
z=zipfile.ZipFile('lecture_v6_gpu.zip')
assert z.testzip() is None
a=json.loads(z.read('experiment.json'));c=json.loads(z.read('progress.json'))
s=a['slides'];st=a['stages']
assert s==read('../v6/slides.json')
def paired(x,y):
 w=sum(i and not j for i,j in zip(y,x));l=sum(i and not j for i,j in zip(x,y))
 return dict(E1=sum(x),E2=sum(y),wins=w,losses=l,both=sum(i and j for i,j in zip(x,y)),p=min(1.,2*sum(math.comb(w+l,k) for k in range(min(w,l)+1))/2**(w+l)))
def blind():
 rows=[]
 for arm in ['E1','E2']:
    for i,r in enumerate(st[arm]):
        if r.get('item'):rows.append((arm,i,r['item']))
 random.Random(42).shuffle(rows)
 return rows
if __name__=='__main__':
 with tempfile.TemporaryDirectory() as d:
    Path(d,'progress.json').write_bytes(z.read('progress.json'))
    assert old.run_study(s,None,None,d,a['model'])==a
 print(paired(*[[bool(v.get('item')) for v in st[k]] for k in ['E1','E2']]))
 for k in ['E1','E2']:
    print(k,Counter('skipped' if not x else 'valid' if x['item'] else 'blank' if x['raw'].strip()=='{}' else 'bad' for x in st[k]))
 for j,(_,i,x) in enumerate(blind(),1):print(j,s[i]['id'],x['q'],x['answer'],'|','/'.join(x['wrong']),'=>',x['why'][:135])
