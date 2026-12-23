from decisions import *
from contrast import contrast
def supplemental():
    group=read('study.json')['open']
    with zipfile.ZipFile('lecture_v5_contrast.zip') as archive:
        assert archive.testzip() is None
        run=json.loads(archive.read('contrast.json'));votes=json.loads(archive.read('votes.json'))
        assert json.loads(archive.read('meta.json'))['revision']=='989aa7980e4cf806f80c7fef2b1adb7bc71aa306'
    rev=read('models.json')['Qwen/Qwen3-8B']['revision']
    todo=[(r['id']+'/3',contrast(r),300) for r in group]
    assert run['revision']==rev and run['fingerprint']==sha([rev,todo]) and set(run['raw'])=={key for key,_,_ in todo}
    result=[]
    for src in group:
        r=item(src,'q8-3',run['raw'][src['id']+'/3'])
        v=votes.get(r['uid'],{})
        if not r['errors']:assert len(v['votes'])==len(v['p'])==4 and all(abs(sum(p)-1)<1e-4 for p in v['p'])
        r.update(grade(r,v),open=True,winner=False,votes=v.get('votes',[]))
        result.append(r)
    return result
verdicts='FAAAP+CF+L +ACPJ+LFDC C+++F+F+CC'.replace(' ','')
def experiment():
    initial=classify(rows())
    stats=summary(initial)
    more=supplemental()
    assert sha(more)==read('extra-lock.json') and len(verdicts)==30
    for r,v in zip(more,verdicts):
        assert r['q'] or v=='J'
        r.update(accepted=v=='+',decision=v,note=reasons[v])
    stats['extra']=dict(total=len(more),valid=sum(not r['errors'] for r in more),passed=sum(r['passed'] for r in more),accepted=sum(r['accepted'] for r in more),both=sum(r['accepted'] and r['passed'] for r in more))
    full=[r for r in initial if r['open']]+more
    winners=best(full)
    stats['extended']=dict(total=len(winners),accepted=sum(r['accepted'] for r in winners),any_good=len({r['id'] for r in full if r['accepted']}))
    from sensitivity import sensitivity
    stats['sensitivity']=sensitivity(initial+more)
    return initial+more,stats
if __name__=='__main__':
    group=supplemental()
    if sys.argv[1:]==['lock']:
        with Path('extra-lock.json').open('x') as out:out.write(json.dumps(sha(group)))
    elif sys.argv[1:]==['review']:
        for i,r in enumerate(group,1):
            print(i,r['id'],r['q'] or '∅')
            if r['q']:print('+',r['options'][r['correct']],'|',' / '.join(s for j,s in enumerate(r['options']) if j!=r['correct']),'//',r['why'])
    else:
        rr,stats=experiment()
        print(stats['extra'],stats['extended'])
        print([(r['id'],r['passed'],r['decision']) for r in rr[-30:]])
