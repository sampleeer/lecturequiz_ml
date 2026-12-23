"""Automatic arms use no manual taxonomy, old audit or reference grades."""
import sys,json,time,random
from graph_auto import norm,build,lookup
from transfer import transfer,experiment
from extract import read,write,D,R,ROOT
def question(x):return 'query: '+x['q']
def term(v):return 'passage: '+v
def dot(a,b):return sum(x*y for x,y in zip(a,b,strict=True))
def decode(s):
    try:
        vs=json.loads(s.strip().removeprefix('```json').strip().strip('`'))
        if not isinstance(vs,list):return []
        vals=[x if isinstance(x,str) else x['answer'] for x in vs]
        return [v.strip() for v in vals if isinstance(v,str) and v.strip()]
    except (KeyError,ValueError,TypeError):return []
def inputs():
    return {**experiment.items(),**transfer()}
def pools(graph):
    out={}
    for folder,items in [(D.parent/'run',experiment.items()),(R,transfer())]:
        raw={m:read(folder/(m+'.json')) for m in ['E0','E1','E3']}
        for i,x in items.items():
            arms={m:decode(raw[m][i]) for m in raw}
            deck=i.split('-')[0]
            options={}
            for arm,source in [('S2','rules'),('L2','model'),('A2','all')]:
                options[arm]=[h['text'] for h in lookup(graph,deck,x['answer'],source)]
            out[i]=dict(E0=arms['E0'][:3],**options,E1=arms['E1'][:3],E3=arms['E3'][:6])
    return out
def rerank(pool,x,vec,peers):
    alias={norm(t) for t in peers}
    seen={norm(x['answer'])}
    rows=[]
    for t in pool:
        if not norm(t) or norm(t) in seen or len(t)>65 or len(t.split())>7:continue
        seen.add(norm(t))
        v=vec[term(t)]
        match=norm(t) in alias
        score=0.5*dot(vec[question(x)],v)+0.5*dot(vec[term(x['answer'])],v)+0.04*match
        rows.append(dict(text=t,graph=match,base=round(score,6)))
    picked=[]
    for _ in range(3):
        live=[r for r in rows if r['text'] not in picked]
        if not live:break
        for r in live:
            penalty=max((dot(vec[term(r['text'])],vec[term(t)]) for t in picked),default=0)
            r['score']=round(r['base']-0.20*penalty,6)
        picked.append(max(live,key=lambda r:r['score'])['text'])
    return picked,rows
def vectors(texts,replay):
    f=R/'embeddings.json'
    if replay:
        cache=read(f)
        assert cache['texts']==texts,'Нужно пересчитать векторы'
        return dict(zip(texts,cache['values'],strict=True))
    import os,hashlib
    os.environ['HF_HUB_OFFLINE']='1'
    import torch, transformers
    from transformers import AutoModel,AutoTokenizer
    tic=time.monotonic()
    path=ROOT/'v3/e5'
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
def main(replay):
    graph=build(read(D/'pages.json'),read(R/'taxonomy.json'))
    write(R/'graph.json',graph)
    data=pools(graph)
    write(R/'pools.json',data)
    qs=inputs()
    texts=sorted({question(x) for x in qs.values()}|{term(x['answer']) for x in qs.values()}|
                 {term(t) for p in data.values() for t in p['E1']+p['E3']+p['A2'][:3]})
    vec=vectors(texts,replay)
    results={}
    logs={}
    for i,p in data.items():
        results[i]={m:p[m][:3] for m in ['E0','S2','L2','A2']}
        logs[i]={}
        for m,peers in [('N4',[]),('A4',p['A2'])]:
            pool=p['E1']+peers[:3]+p['E3']
            results[i][m],logs[i][m]=rerank(pool,qs[i],vec,peers)
    write(R/'ranking.json',logs)
    write(R/'auto.json',results)
    # Previous manual arms joined for evaluation only.
    old=read(D.parent/'run/results.json')
    for i in experiment.items():
        for m in ['E2','E4']:results[i][m]=old[i][m]['selected']
    write(R/'results.json',results)
    pairs=sorted({(i,t) for i,rs in results.items() for ds in rs.values() for t in ds})
    random.Random(229).shuffle(pairs)
    write(R/'pairs.json',[dict(id=i,text=t) for i,t in pairs])
    print(len(graph['nodes']),'nodes;',len(graph['groups']),'groups;',len(graph['rejected']),'unverified;',len(pairs),'pairs')
    for i,p in results.items():print(i,' | '.join(k+' '+','.join(p[k]) for k in ['A2','N4','A4']))
if __name__=='__main__':main('--replay' in sys.argv)
