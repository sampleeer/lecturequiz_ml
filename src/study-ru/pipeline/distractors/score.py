import csv,json,sys
from collections import Counter
from rank import BASE,R,canon,read,write,items
def evaluate(path):
    audit=json.loads(path.read_text())
    marks={(x['id'],x['text']):x['grade'] for x in audit}
    assert len(audit)==len(marks) and set(marks)=={(r['id'],r['text']) for r in read('candidates.json')}
    assert set(marks.values())<=set('PWKU')
    result=read('results.json')
    rows=[]
    for i,arms in result.items():
        for m,v in arms.items():
            ds=v['selected']
            g=[marks[i,t] for t in ds]
            unique=len(set(map(canon,ds+[items()[i]['answer']])))==4
            rows.append(dict(id=i,method=m,grades=''.join(g),plausible=g.count('P'),
                      risk=int('K' in g),unconfirmed=g.count('U'),
                      full=int(unique and g==['P']*3),options=' | '.join(ds)))
    summary={}
    for m in sorted(result[next(iter(result))]):
        rs=[x for x in rows if x['method']==m]
        grades=Counter(''.join(x['grades'] for x in rs))
        summary[m]={**{k:grades[k] for k in 'PWKU'},'risk':sum(x['risk'] for x in rs),
                    'full':sum(x['full'] for x in rs)}
        for key in ('plausible','full'):
            diff=[x[key]-y[key] for x,y in zip(rs,[r for r in rows if r['method']=='E0'],strict=True)]
            summary[m][key+'_win_tie_loss']=[sum(z>0 for z in diff),diff.count(0),sum(z<0 for z in diff)]
    return rows,summary
if __name__=='__main__':
    dest='reviewer-' if len(sys.argv)>1 else ''
    rows,s=evaluate(BASE/sys.argv[1] if dest else BASE/'review.json')
    with (R/(dest+'scores.tsv')).open('w',encoding='utf-8-sig',newline='') as f:
        out=csv.DictWriter(f,fieldnames=rows[0],delimiter='\t')
        out.writeheader()
        out.writerows(rows)
    write(R/(dest+'summary.json'),s)
    for k,v in s.items():print(k,v)
    secs=Counter()
    for b in map(json.loads,(R/'calls.jsonl').read_text().splitlines()):
        secs[b['jobs'][0]['stage']]+=b['seconds']
    print(secs)
