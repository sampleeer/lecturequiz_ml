"""Evaluation only. Never imported by selection or inference."""
import csv,sys
from relations import *
from aliases import distinct
METHODS=dict(E0='Прямая генерация',A2='Граф без типов',T2='Граф с типами',A4='Прежний гибрид',T4='Две метки, строго',D4='Две метки, черновик',G4='По названиям, строго',F4='По названиям, черновик',B4='Отсев по согласию',R4='Правила написания')
def prior():
    result={}
    for path in [D.parent/'review.json',D/'audit.json']:
        for c in read(path):
            k=c['id'],norm(c['text'])
            if k in result:assert result[k]['grade']==c['grade']
            result[k]=c
    return result
def prepare(save):
    prev=prior()
    new={}
    if save:
        for line in (HERE/'extra.tsv').read_text().splitlines():
            if not line.strip():continue
            ids,why=line.split('\t')
            grade,*nums=ids.split()
            for j in map(int,nums):
                assert j not in new and grade in 'PWKU'
                new[j]=dict(grade=grade,why=why)
    rows=[]
    for j,c in enumerate(read(OUT/'pairs.json'),1):
        p=prev.get((c['id'],norm(c['text'])))
        if not p:
            print(j,c['id'],c['text'])
            if not save:continue
            p=new.pop(j)
        rows.append(dict(c,grade=p['grade'],why=p['why'],source='prior' if 'id' in p else 'new'))
    if save:
        assert not new
        write(HERE/'audit.json',rows)
def score(path):
    raw=read(path)
    grades={(r['id'],r['text']):r['grade'] for r in raw}
    assert set(grades.values())<=set('PWKU') and len(grades)==len(raw)
    assert set(grades)=={(r['id'],r['text']) for r in read(OUT/'pairs.json')}
    qs=dataset();pages=read(D/'pages.json')
    rows=[]
    for i,rs in read(OUT/'results.json').items():
        for m,ts in rs.items():
            g=''.join(grades[i,t] for t in ts)
            ok=distinct([qs[i]['answer']]+ts,pages[i.split('-')[0]])
            baseline={norm(t):grades[i,t] for t in rs['A4']}
            here={norm(t):grades[i,t] for t in ts}
            rows.append(dict(id=i,sample='pilot' if i in read(D.parent/'run/items.json') else 'transfer',
                method=m,P=g.count('P'),W=g.count('W'),K=g.count('K'),U=g.count('U'),
                slots=len(ts),complete=int(len(ts)==3),full=int(g=='PPP' and ok),risk=int('K' in g),
                lost=sum(k not in here and v=='P' for k,v in baseline.items()),
                gained=sum(k not in baseline and v=='P' for k,v in here.items()),
                grades=g,options=' | '.join(ts)))
    return rows
def aggregate(rows):
    results={}
    for sample in ['pilot','transfer','all']:
        results[sample]={}
        for m in METHODS:
            rs=[r for r in rows if r['method']==m and (sample=='all' or r['sample']==sample)]
            metrics={k:sum(r[k] for r in rs) for k in ('P','W','K','U','slots','complete','full','risk','lost','gained')}
            ref={r['id']:r['P'] for r in rows if r['method']=='A4'}
            d=[r['P']-ref[r['id']] for r in rs]
            assert sum(d)==metrics['gained']-metrics['lost']
            results[sample][m]=dict(n=len(rs),**metrics,wtl=[sum(x>0 for x in d),d.count(0),sum(x<0 for x in d)])
    return results
def report(path,prefix):
    rows=score(path)
    summary=aggregate(rows)
    write(OUT/(prefix+'summary.json'),summary)
    with (OUT/(prefix+'scores.tsv')).open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],delimiter='\t')
        writer.writeheader();writer.writerows(rows)
    for m in METHODS:
        print(m,*[list(summary[s][m][k] for k in ['P','slots','full','risk']) for s in summary])
if __name__=='__main__':
    if len(sys.argv)==1:report(HERE/'audit.json','')
    elif sys.argv[1] in ('--todo','--prepare'):prepare('--prepare' in sys.argv)
    else:report(sys.argv[1],'expert-')
