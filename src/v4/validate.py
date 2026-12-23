"""Read only the expected data files. No extraction or code execution."""
import json, hashlib, sys, math, zipfile, shutil
from pathlib import Path
from collections import Counter
from common import dataset, package, issues, norm

def digest(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()

def inputs():
    data=json.loads(Path('input.json').read_text())
    data['test']=json.loads(Path('holdout.json').read_text())
    seen=set()
    for rows in data.values():
        lecs={r['lecture'] for r in rows}
        assert not lecs & seen
        seen.update(lecs)
    flat=sum(data.values(),[])
    for field in ('id','quote'):
        assert len({norm(r[field]) for r in flat})==len(flat)
    for r in flat:
        assert norm(r['answer']) in norm(r['quote']), r['id']
        package(r,'','check')
    return data

def verify(data,path='lecture_v4.zip'):
    with zipfile.ZipFile(path) as archive:
        def read(name):
            assert archive.namelist().count(name)==1 and archive.getinfo(name).file_size<25_000_000
            return json.loads(archive.read(name))
        run={s:read(s+'.json') for s in ['meta','teacher','train','valid','selection','history','before','after']}
        assert archive.testzip() is None
        assert archive.getinfo('adapter/adapter_model.safetensors').file_size>10000
        assert read('adapter/adapter_config.json')['r']==8
    assert run['meta']['data']==digest(data) and run['meta']['seed']==42
    rows=data['train']+data['valid']
    raw=run['teacher']
    assert [dict(r,teacher=t['teacher']) for r,t in zip(rows,raw)]==raw and len(raw)==len(rows)
    n=len(data['train'])
    for split,records in [('train',raw[:n]),('valid',raw[n:])]:
        assert dataset(records)==run[split] and run[split]
    for label in ('before','after'):
        assert len(run[label])==len(data['test'])
        for r,item in zip(data['test'],run[label]):
            q=item['question']
            assert item==dict(**package(r,q,label),errors=issues(q,r)),r['id']
    h=run['history']
    assert [r['epoch'] for r in h]==[0,1,2] and all(math.isfinite(r['validation']) for r in h)
    assert min(h,key=lambda r:r['validation'])['epoch']==run['selection']['best_epoch']
    return run

if __name__=='__main__':
    if not __debug__:sys.exit('Run without -O')
    data=inputs()
    print('sha256',digest(data))
    if sys.argv[1:]==['--input']:sys.exit()
    path=Path(sys.argv[1] if len(sys.argv)>1 else 'lecture_v4.zip')
    run=verify(data,path)
    print('Accepted',len(run['train']),len(run['valid']),run['selection'],run['history'])
    for label in ('before','after'):
        print(label,sum(not r['errors'] for r in run[label]),'/',len(run[label]))
    dest=Path('lecture_v4.zip')
    if not dest.exists():shutil.copyfile(path,dest)
    assert dest.read_bytes()==path.read_bytes(),'Use a new folder for a different run'
