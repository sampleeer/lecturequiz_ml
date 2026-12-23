"""Rebuild candidates from raw model output. MLX v4 votes are diagnostic only."""
from pipeline import *
from collections import Counter
import sys
ROOT=Path(__file__).resolve().parent
def unpack(archive=None):
    data=read('study.json')
    with zipfile.ZipFile(archive or 'lecture_v5_compare.zip') as z:
        assert z.testzip() is None
        g=json.loads(z.read('generation5.json'))
        if archive is None:assert g['raw']==cloud_data(data)
        assert g['revision']==read('models.json')['Qwen/Qwen3-8B']['revision']
        assert g['fingerprint']==sha([g['revision'],tasks(data,[0,1])])
        assert set(g['raw'])=={key for key,_,_ in tasks(data,[0,1])}
        q=json.loads(z.read('q4.json'))
        assert q['revision']=='cdbee75f17c01a7cc42f958dc650907174af0554'
        assert q['fingerprint']==sha(tasks(data,[2]))
        assert set(q['raw'])=={key for key,_,_ in tasks(data,[2])}
        v=json.loads(z.read('votes.json'))
        m=json.loads(z.read('meta.json'))
        assert m['revision']=='989aa7980e4cf806f80c7fef2b1adb7bc71aa306'
    return q['raw'],v,m,g['raw']
def rows(archive=None):
    data=read('study.json')
    raw,v,m,q8=unpack(archive)
    items=build(data,'v4') if archive is None else []
    items.extend(item(r,'q8',q8[r['id']+'/fixed'],True) for r in data['fixed'])
    items.extend(item(r,'q8-'+str(t),q8[r['id']+'/'+str(t)]) for t in (0,1) for r in data['open'])
    items.extend(item(r,'q4',raw[r['id']+'/fixed'],True) for r in data['fixed'])
    items.extend(item(r,'q4-2',raw[r['id']+'/2']) for r in data['open'])
    assert len({r['uid'] for r in items})==len(items)==(210 if archive is None else 150)
    old=read('votes-v4.json') if archive is None else {}
    assert set(v)=={r['uid'] for r in items if not r['errors'] and r['model'].startswith('q')}
    for r in items:
        r['open']='-' in r['model']
        v0=(v if r['model'].startswith('q') else old).get(r['uid'],{})
        if not r['errors']:
            assert len(v0['votes'])==len(v0['p'])==4
            assert all(len(p)==5 and abs(sum(p)-1)<1e-4 for p in v0['p'])
        r.update(grade(r,v0))
        r['votes']=v0.get('votes',[])
    return items
def anonymize(items):
    def order(r):return sha(['audit-5',r['uid']])
    assigned={}
    for task in ('fixed','open'):
        sources=read('study.json')[task]
        for i,src in enumerate(sources,1):
            group=sorted([r for r in items if r['id']==src['id'] and r['open']==(task=='open')],key=order)
            for letter,r in zip('abcd',group):
                code=task[0]+str(i)+letter
                assigned[code]=r
    return assigned
def masked(items,task,start,stop):
    for code,r in anonymize(items).items():
        if code[0]!=task or not start<=int(code[1:-1])<=stop:continue
        if code[-1]=='a':
            print('\n'+code[:-1],r['quote'])
            if task=='f':print('Ключ',r['options'][r['correct']],'|',*[o for j,o in enumerate(r['options']) if j!=r['correct']],sep=' / ')
        print(code[-1],r['q'] or '∅')
        if task=='o' and r['q']:
            print('+',r['options'][r['correct']], ' | '.join(['']+[s for j,s in enumerate(r['options']) if j!=r['correct']]),'//',r['why'])
if __name__=='__main__':
    items=rows()
    if len(sys.argv)>1: masked(items,sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
    else:print(len(items),Counter(r['model'] for r in items if r['passed']))
