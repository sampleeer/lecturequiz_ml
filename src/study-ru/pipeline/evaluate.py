"""Recompute paired metrics from raw local outputs. Standard library only."""
import argparse, hashlib, json, math, random, re, statistics, unicodedata
from collections import Counter
from pathlib import Path
from generate import prompt

PANEL='n1-15 n1-24 n1-37 n1-90 e1-73 e1-79 e1-105 e1-137 n3-20 n3-96 n3-103 n3-136'.split()
MODELS={'S':'run.jsonl','L':'run4.jsonl'}

def norm(s):
    s=unicodedata.normalize('NFKC',s).casefold().replace('ё','е').replace('−','-')
    return ' '.join(s.strip(' .!?«»"').split())

def parse(raw):
    t=re.sub(r'^\s*```(?:json)?\s*|\s*```\s*$','',raw.strip(),flags=re.I)
    try: x=json.loads(t)
    except ValueError: return None,'json'
    if x=={}:return None,'empty'
    if not isinstance(x,dict) or not all(isinstance(x.get(k),str) and norm(x[k]) for k in ['q','answer','why']):return None,'fields'
    if not x['q'].strip().endswith('?') or not isinstance(x.get('wrong'),list) or len(x['wrong'])!=3:return None,'shape'
    opts=[x['answer'],*x['wrong']]
    if not all(isinstance(o,str) and norm(o) for o in opts) or len(set(map(norm,opts)))!=4:return None,'options'
    return x,'ok'

def flags(x,s):
    q,a=map(norm,[x['q'],x['answer']])
    def numbers(y):return set(re.findall(r'(?<!\w)\d+(?:[.,]\d+)?(?!\w)',norm(y)))
    def contains(a,t):return bool(re.search(r'(?<!\w)'+re.escape(a)+r'(?!\w)',t))
    if numbers(a)-numbers(s['quote']+' '+x['q']): yield 'new_number'
    if contains(a,q):yield 'in_question'
    lengths=sorted(len(norm(w)) for w in x['wrong'])
    if len(a)>2*lengths[1]: yield 'long_key'
    if not re.search('[а-я]',q):yield 'language'
    if re.search(r'на (?:этом )?слайде|во фрагменте|в (?:данном )?тексте|на рисунке',q):yield 'reference'
    opts=[a]+list(map(norm,x['wrong']))
    for pair in [('sgd','стохастический градиентный спуск'),('relu','rectified linear unit'),('переобучение','оверфиттинг'),('самовнимание','self-attention'),('остаточная сеть','resnet')]:
        if set(pair)<=set(opts): yield 'aliases';break

def loadrun(path,model):
    rows=[]
    for line in Path(path).read_text().splitlines():
        r=json.loads(line)
        s=r['slide']
        assert r['prompt']==prompt(s,r['arm']) and r['arm'] in ('A','B')
        x,reason=parse(r['raw'])
        key=model+r['arm']+'/'+s['id']
        blind=hashlib.sha256((key+line).encode()).hexdigest()[:12]
        opts=[x['answer'],*x['wrong']] if x else []
        random.Random(blind).shuffle(opts)
        rows.append(dict(key=key,blind=blind,arm=model+r['arm'],slide=s,item=x,options=opts,
                         status=reason,flags=sorted(flags(x,s)) if x else [],seconds=r['seconds'],raw=r['raw']))
    assert len({x['key'] for x in rows})==len(rows)>0
    return rows

def study(models=MODELS):
    rows=[r for m,path in models.items() for r in loadrun(path,m)]
    ids={x['slide']['id']:x['slide'] for x in rows}
    assert all(x['slide']==ids[x['slide']['id']] for x in rows)
    assert len(rows)==len(ids)*len(models)*2, 'Неполный прогон'
    return rows

def paired(a,b):
    assert set(a)==set(b) and a
    w=sum(bool(b[i]) and not a[i] for i in a)
    l=sum(bool(a[i]) and not b[i] for i in a)
    n=w+l
    return dict(n=len(a),a=sum(map(bool,a.values())),b=sum(map(bool,b.values())),wins=w,losses=l,
        delta_pp=round(100*(w-l)/len(a),2),p_exact=min(1.,2*sum(math.comb(n,i) for i in range(min(w,l)+1))/2**n))

def summarize(rows,accept=None):
    results={}
    vals={}
    for arm in sorted(set(r['arm'] for r in rows)):
        group=[r for r in rows if r['arm']==arm]
        vals[arm]={r['slide']['id']:bool(r['item']) and (accept is None or accept[r['blind']]) for r in group}
        results[arm]=dict(n=len(group),status=Counter(x['status'] for x in group),
            flags=Counter(f for x in group for f in x['flags']),unflagged=sum(bool(x['item']) and not x['flags'] for x in group),
            median_sec=round(statistics.median(x['seconds'] for x in group),2),passed=sum(vals[arm].values()))
    return dict(arms=results,pairs={a+'_'+b:paired(vals[a],vals[b]) for a,b in [('SA','SB'),('LA','LB'),('SA','LA'),('SB','LB')] if a in vals and b in vals})

def kappa(a,b):
    n=len(a)
    if not n:return None
    po=sum(x==y for x,y in zip(a,b))/n
    pa,pb=sum(a)/n,sum(b)/n
    pe=pa*pb+(1-pa)*(1-pb)
    return dict(agreement=po,kappa=(po-pe)/(1-pe) if pe<1 else None)

def review(rows,files):
    data=[json.loads(Path(f).read_text()) for f in files]
    if len(data)!=2 or not all(d['reviewer'].strip() for d in data) or data[0]['reviewer']==data[1]['reviewer']:
        raise ValueError('Нужны два разных рецензента')
    valid={x['blind']:x for x in rows if x['item']}
    marks=[]
    for d in data:
        if set(d['marks'])!=set(valid):raise ValueError('Неполная разметка или другая версия запуска')
        accepted={}
        for i,r in valid.items():
            m=d['marks'][i]
            assert m['choice'] in r['options']+['?'] and len(m['checks'])==7 and all(type(x)==bool for x in m['checks'])
            accepted[i]=m['choice']==r['item']['answer'] and all(m['checks'])
        marks.append(accepted)
    return dict(consensus=summarize(rows,{k:all(m[k] for m in marks) for k in valid}),
        between=kappa(*[[m[k] for k in valid] for m in marks]),
        disagreements=[k for k in valid if marks[0][k]!=marks[1][k]])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--panel',action='store_true')
    p.add_argument('--review',nargs=2)
    p.add_argument('--single',help='Один новый JSONL с двумя условиями')
    args=p.parse_args()
    rows=study({'S':args.single} if args.single else MODELS)
    if args.panel:rows=[r for r in rows if r['slide']['id'] in PANEL]
    print(json.dumps(review(rows,args.review) if args.review else summarize(rows),indent=2,ensure_ascii=False))
