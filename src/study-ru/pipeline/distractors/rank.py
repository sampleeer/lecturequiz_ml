"""Generate E2, select E3/E4. Never reads review labels."""
import re, json, math, sys, time, random
from experiment import BASE,items,sha,write
R=BASE/'run'
def read(name):return json.loads((R/name).read_text())
def norm(t):return re.sub(r'[^а-яa-z0-9]','',t.casefold().replace('ё','е'))
def graph():
    labels,groups={},{}
    for line in (BASE/'graph.tsv').read_text().splitlines():
        cat,*nodes=line.split('\t')
        for node in nodes:
            label,*alts=node.split('|')
            groups[label]=cat
            for alt in [label,*alts]:
                if labels.setdefault(norm(alt),label)!=label:raise ValueError(alt)
    return labels,groups
labels,groups=graph()
def canon(t):return labels.get(norm(t),norm(t))
def peers(t):
    k=canon(t)
    return sorted([s for s,g in groups.items() if s!=k and groups.get(k)==g],key=norm)
def parse(raw,m):
    try:
        xs=json.loads(raw.strip().removeprefix('```json').strip().strip('`'))
        if not isinstance(xs,list):raise ValueError
        out=[]
        for x in xs:
            v=x['answer'] if m=='E1' else x
            reason=x['error'] if m=='E1' else ''
            if not isinstance(v,str) or not v.strip() or not isinstance(reason,str):raise ValueError
            out.append(dict(text=v.strip(),origin=m,error=reason))
        return out
    except (ValueError,TypeError,KeyError):return []
def build():
    raw={m:read(m+'.json') for m in ['E0','E1','E3']}
    data={}
    for i,x in items().items():
        p={m:parse(t[i],m) for m,t in raw.items()}
        p['E2']=[dict(text=v,origin='E2',error='') for v in peers(x['answer'])[:3]]
        p['E4']=p['E1'][:3]+p['E2']+p['E3'][:6]
        data[i]=p
    return data

def vectors(texts,replay):
    f=R/'embeddings.json'
    if replay:
        cache=read(f.name)
        assert cache['texts']==texts,'Нужно пересчитать векторы'
        return dict(zip(texts,cache['values'],strict=True))
    import os,hashlib
    os.environ['HF_HUB_OFFLINE']='1'
    import torch, transformers
    from transformers import AutoModel,AutoTokenizer
    tic=time.monotonic()
    path=BASE/'../../../v3/e5'
    torch.set_num_threads(2)
    tok=AutoTokenizer.from_pretrained(path,local_files_only=True)
    model=AutoModel.from_pretrained(path,local_files_only=True).eval()
    vs=[]
    with torch.no_grad():
        for j in range(0,len(texts),16):
            tokens=tok(texts[j:j+16],padding=True,truncation=True,max_length=256,return_tensors='pt')
            mask=tokens.attention_mask[:,:,None]
            h=model(**tokens).last_hidden_state
            vs.extend(torch.nn.functional.normalize((h*mask).sum(1),dim=1).tolist())
    with open(path/'model.safetensors','rb') as fd:
        h=hashlib.sha256()
        for chunk in iter(lambda:fd.read(1024**2),b''):h.update(chunk)
    write(f,dict(texts=texts,values=vs,model='intfloat/multilingual-e5-small',digest=h.hexdigest(),
                 torch=torch.__version__,transformers=transformers.__version__,seconds=round(time.monotonic()-tic,3)))
    return dict(zip(texts,vs,strict=True))
def dot(a,b):return sum(x*y for x,y in zip(a,b,strict=True))
def query(x):return 'query: '+x['q']
def term(t):return 'passage: '+t
def rank(pool,x,vec,hybrid):
    rows=[]
    key=canon(x['answer'])
    seen={key}
    for c in pool:
        a=c['text']
        k=canon(a)
        status='ключ' if k==key else 'повтор' if k in seen else 'форма' if not norm(a) or len(a)>65 or len(a.split())>7 else 'ниже порога отбора'
        seen.add(k)
        v=vec[term(a)]
        match=groups.get(k)==groups.get(key) and key in groups
        score=0.5*dot(vec[query(x)],v)+0.5*dot(vec[term(x['answer'])],v)+(0.04 if hybrid and match else 0)
        rows.append(dict(c,category=match,status=status,base=round(score,6)))
    picked=[]
    for _ in range(3):
        live=[r for r in rows if r['status']=='ниже порога отбора']
        if not live:break
        for r in live:
            penalty=max((dot(vec[term(r['text'])],vec[term(t)]) for t in picked),default=0)
            r['score']=round(r['base']-0.20*penalty,6)
        top=max(live,key=lambda r:r['score'])
        picked.append(top['text'])
        top.update(status='выбран',place=len(picked))
    return dict(selected=picked,pool=rows)

def main(replay):
    data=build()
    frozen=items()
    assert frozen==read('items.json')
    texts=sorted({query(x) for x in frozen.values()} | {term(x['answer']) for x in frozen.values()} |
        {term(c['text']) for p in data.values() for m in ['E3','E4'] for c in p[m]})
    vec=vectors(texts,replay)
    results={}
    for i,p in data.items():
        results[i]={m:rank(cs,frozen[i],vec,m=='E4') if m in ('E3','E4') else
            dict(selected=[c['text'] for c in cs[:3]],pool=cs) for m,cs in sorted(p.items())}
    write(R/'results.json',results)
    pairs=sorted({(i,c['text']) for i,p in data.items() for cs in p.values() for c in cs})
    random.Random(3491).shuffle(pairs)
    write(R/'candidates.json',[dict(id=i,text=t) for i,t in pairs])
    print(len(pairs),'distinct question-option pairs')
if __name__=='__main__':main('--replay' in sys.argv)
