"""One assessment per question and option. Methods are invisible to the blind reviewer."""
import json,sys,csv,collections
from compare_auto import inputs
from graph_auto import norm
from aliases import distinct as unique_options
from extract import read,write,D,R
def init():
    old={(r['id'],norm(r['text'])):r for r in read(D.parent/'review.json')}
    todo=[]
    for j,c in enumerate(read(R/'pairs.json'),1):
        if (c['id'],norm(c['text'])) not in old:todo.append((c['id'],j,c['text']))
    for i in inputs():
        print(i, ' '.join(f'{j}={v}' for k,j,v in todo if k==i))
    return old
def materialize():
    old=init()
    pairs=read(R/'pairs.json')
    overrides={}
    for l in (D/'extra.tsv').read_text().splitlines():
        if not l.strip():continue
        ns,why=l.split('\t')
        g,*indices=ns.split()
        for j in map(int,indices):
            assert j not in overrides
            overrides[j]=dict(grade=g,why=why)
    rows=[]
    for j,c in enumerate(pairs,1):
        r=old.get((c['id'],norm(c['text'])))
        if r:
            assert j not in overrides
            rows.append(dict(**c,grade=r['grade'],why=r['why'],source='prior'))
        else:rows.append(dict(**c,**overrides[j],source='new'))
    write(D/'audit.json',rows)
def score(path):
    review=read(path)
    marks={(x['id'],x['text']):x['grade'] for x in review}
    assert len(review)==len(marks) and set(marks)=={(r['id'],r['text']) for r in read(R/'pairs.json')}
    assert set(marks.values())<=set('PWKU')
    pages=read(D/"pages.json")
    rows=[]
    for i,rs in read(R/'results.json').items():
        key=inputs()[i]['answer']
        for m,ds in rs.items():
            grades=''.join(marks[i,t] for t in ds)
            opts=[key]+ds
            distinct=unique_options(opts,pages[i.split('-')[0]])
            rows.append(dict(sample='transfer' if i.startswith(('e2-','e6-')) else 'pilot',id=i,method=m,
               grades=grades,duplicate=int(not distinct),slots=len(ds),complete=int(len(ds)==3),P=grades.count('P'),
               risk=int('K' in grades),full=int(grades=='PPP' and distinct),options=' | '.join(ds)))
    return rows
def summarize(rows):
    out={}
    for split in ['pilot','transfer']:
        out[split]={}
        for m in ['E0','E2','E4','S2','L2','A2','N4','A4']:
            xs=[r for r in rows if r['sample']==split and r['method']==m]
            if not xs:continue
            ref={r['id']:r['P'] for r in rows if r['method']=='E0'}
            delta=[r['P']-ref[r['id']] for r in xs]
            out[split][m]=dict(n=len(xs),**{k:sum(r[k] for r in xs) for k in ['slots','complete','P','risk','full']},
                             wtl=[sum(i>0 for i in delta),delta.count(0),sum(i<0 for i in delta)])
    return out
if __name__=='__main__':
    if '--todo' in sys.argv:init();sys.exit()
    if '--prepare' in sys.argv:materialize();sys.exit()
    external=len(sys.argv)>1
    rows=score(sys.argv[1] if external else D/'audit.json')
    summary=summarize(rows)
    prefix='expert-' if external else ''
    write(R/(prefix+'summary.json'),summary)
    with (R/(prefix+'scores.tsv')).open('w',encoding='utf-8-sig',newline='') as f:
        dest=csv.DictWriter(f,fieldnames=rows[0],delimiter='\t')
        dest.writeheader()
        dest.writerows(rows)
    for k,t in summary.items():
        for m,r in t.items():print(k,m,*r.values())
