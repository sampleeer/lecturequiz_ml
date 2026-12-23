"""Generate a blind review sheet and score two independent ratings of paired MCQs."""
import sys,json,random,zipfile,math,hashlib
from pathlib import Path
def load(p):return json.loads(Path(p).read_text())
def sheet(run):
    with zipfile.ZipFile(run) as z:result=json.loads(z.read('experiment.json'))
    slides=result['slides']
    if slides not in (load('inputs.json'),load('lectures.json')):raise ValueError('Неизвестный набор')
    if result.get('protocol')!='6.1':raise ValueError('Используйте архив v6.1')
    rng=random.Random(42)
    pairs=[]
    for arm in ['E1','E4']:
        records=result['stages'][arm]
        assert len(records)==len(slides)
        for src,row in zip(slides,records):
            x=row.get('item')
            if not x:continue
            opts=[x['answer']]+x['wrong']
            rng.shuffle(opts)
            pairs.append(((arm,src['id']),dict(q=x['q'],options=opts,correct=opts.index(x['answer']),why=x['why'],quote=src['quote'])))
    rng.shuffle(pairs)
    keys={};items=[]
    for i,(pair,item) in enumerate(pairs):
        uid=str(i+1)
        keys[uid]=pair
        items.append(dict(id=uid,**item))
    if not items:raise ValueError('Обе версии выдали 0 из 30')
    version=hashlib.sha256(json.dumps([keys,items],sort_keys=True).encode()).hexdigest()[:16]
    return keys,dict(version=version,tasks={'full':items})
def evaluate(keys,data,a,b):
    if a['version']!=data['version'] or b['version']!=data['version']:raise ValueError('Версии различаются')
    ok={k:set() for k in ['E1','E4']}
    for x in data['tasks']['full']:
        uid=x['id']
        arm,src=keys[uid]
        answers=[r['results'].get(uid,{}) for r in (a,b)]
        if any(y.get('decision') not in ('Принять','Исправить','Отклонить') or y.get('answer') not in range(6) for y in answers):
            raise ValueError('Не все задания оценены')
        if all(y['answer']==x['correct'] and y['decision']=='Принять' for y in answers):ok[arm].add(src)
    N=len(load('inputs.json'))
    for arm,passed in ok.items():
        print(arm,'принято',len(passed),'из',N,'выдано',sum(k==arm for k,s in keys.values()))
    w=len(ok['E4']-ok['E1']);l=len(ok['E1']-ok['E4']);n=w+l
    p=min(1.,2*sum(math.comb(n,i) for i in range(min(w,l)+1))/2**n)
    print('Победы E4 / E1 / одинаковый исход',w,l,N-n,'Разность, п.п.',round(100*(w-l)/N,1),'McNemar exact p',round(p,5))
if __name__=='__main__':
    keys,d=sheet(sys.argv[1])
    if len(sys.argv)==2:
        t=Path('review-template.html').read_text().replace('<option value="fixed">Заданный ключ</option>','').replace('<a href="lab.html">К сравнению</a>','').replace('фрагментом лекции','исходным фрагментом')
        Path('review.html').write_text(t.replace('/*REVIEW*/',json.dumps(d,ensure_ascii=False).replace('<','\\u003c')))
        print(len(keys),'заданий для оценки')
    else:evaluate(keys,d,load(sys.argv[2]),load(sys.argv[3]))
