"""Experimental name-based ranking with the same E5 scores and source pool as A4."""
from named import *
def enrich(edges,pools,raw):
    issues={}
    for i,group in edges.items():
        labels,bad=unpack(raw[i],pool(pools[i]))
        if bad:issues[i]=bad
        for k,edge in group.items():
            if k not in labels:continue
            edge['named']=labels[k]
            edge['name_code']=edge['rule'] or labels[k]
    return issues
def conflict(edge):
    code=edge['name_code']
    return bool(edge['rule']) or (code in 'SVGCH' and code==edge['forward']==edge['reverse'])
def by_name(slides,rows,es,vec,fill,guard=False):
    # Use the same frozen similarity and graph bonus as A4.
    if guard=='B4':keep=[r for r in rows if not conflict(es[norm(r['text'])])]
    elif guard=='R4':keep=[r for r in rows if not es[norm(r['text'])]['rule']]
    else:keep=[r for r in rows if es[norm(r['text'])]['name_code'] in ('AU' if fill else 'A')]
    out=[]
    while keep and len(out)<3:
        def priority(r):
            t=r['text']
            sim=max((sum(a*b for a,b in zip(vec['passage: '+t],vec['passage: '+s],strict=True)) for s in out),default=0)
            return (not guard and es[norm(t)]['name_code']=='A'),round(r['base']-0.20*sim,6)
        top=max(keep,key=priority)
        keep.remove(top)
        t=top['text']
        if not any(link(t,v,slides) for v in out):out.append(t)
    return out
def main():
    edges=read(OUT/'edges.json')
    results=read(OUT/'selected.json')
    ranking=read(R/'ranking.json')
    pools=read(R/'pools.json')
    pages=read(D/'pages.json')
    emb=read(R/'embeddings.json')
    vec=dict(zip(emb['texts'],emb['values'],strict=True))
    issues=enrich(edges,pools,read(OUT/'named.json'))
    for i,rs in results.items():
        for m in ['G4','F4','B4','R4']:
            rs[m]=by_name(pages[i.split('-')[0]],ranking[i]['A4'],edges[i],vec,m=='F4',m if m in ('R4','B4') else None)
    pairs=sorted({(i,t) for i,rs in results.items() for ds in rs.values() for t in ds},
                 key=lambda it:hashlib.sha256(json.dumps(it).encode()).hexdigest())
    write(OUT/'pairs.json',[dict(id=i,text=t) for i,t in pairs])
    write(OUT/'typed.json',edges)
    write(OUT/'results.json',results)
    write(OUT/'issues.json',issues)
    print(len(pairs),'pairs, issues',issues)
if __name__=='__main__':main()
