"""Type relations in the candidate subgraph. No audits or manual taxonomy are inputs."""
from relations import *
from collections import Counter
import itertools
def parse(raw,n):
    # Never align a truncated or overlong answer positionally.
    try:
        labels=json.loads(raw.strip().removeprefix('```json').strip().strip('`'))
        if isinstance(labels,list) and len(labels)==n and all(isinstance(t,str) and t in NAMES for t in labels):
            return labels
    except ValueError:pass
    return ['?']*n
def link(a,b,pages):
    if duplicate(a,b,pages):return 'S'
    for expanded,shortened in ((a,b),(b,a)):
        words=expanded.split()
        if (len(words)==2 and len(words[1])>=3 and norm(words[0][0]+words[1])==norm(shortened)
            and any(evidence(expanded,s) and evidence(shortened,s) for s in pages)):
            return 'S'
    short,long=sorted([norm(a),norm(b)],key=len)
    if len(short)>=3 and long.startswith(short):
        tail=long[len(short):]
        if re.fullmatch(r'v?\d+(?:plus)?|\+{1,2}',tail):
            return 'V' if norm(a)==short else 'G'
        # Long single-word abbreviations such as truncation of "-agation".
        if len(short)>=7 and len(short)/len(long)>=0.5 and re.fullmatch('agation|ation|ment|ization|isation',tail):
            return 'S'
    return None
def make_edges(items,pools,pages,graph,jobs,raw):
    votes={i:{} for i in items}
    invalid=[]
    for jid,job in jobs.items():
        labels=parse(raw[jid],len(job['terms']))
        if '?' in labels:invalid.append(jid)
        for t,g in zip(job['terms'],labels,strict=True):
            votes[job['i']].setdefault(norm(t),{})[jid.split('/')[-1]]=g
    edges={}
    for i,x in items.items():
        deck=i.split('-')[0]
        p=pools[i]
        key=x['answer']
        neighbors={norm(h['text']):h['via'] for h in lookup(graph,deck,key)}
        eligible={norm(t) for t in pool(p)}
        edges[i]={}
        for t in unique(pool(p)+p['A2']):
            k=norm(t)
            v=votes[i][k]
            a,b=v['forward'],v['reverse']
            rule=link(key,t,pages[deck])
            code=rule or (a if a==b and a!='?' else 'U')
            hits=[f'{deck}-{j}' for j,page in enumerate(pages[deck],1) if evidence(t,page)]
            edges[i][k]=dict(key=key,text=t,forward=a,reverse=b,rule=rule,relation=code,
                     via=neighbors.get(k,[]),pages=hits,in_pool=k in eligible)
    return edges,invalid
def risk(e):
    return e['rule'] is not None or any(g in 'SVGCH' for g in [e['forward'],e['reverse']])
def tier(e):
    if risk(e):return 3
    if e['relation']=='A':return 0
    if 'A' in (e['forward'],e['reverse']):return 1
    return 2
def next_three(texts,edges,mode,pages):
    out=[]
    for t in texts:
        edge=edges[norm(t)]
        if mode=='strict' and tier(edge)!=0:continue
        if mode=='draft' and tier(edge)==3:continue
        if any(link(t,v,pages) for v in out):continue
        out.append(t)
        if len(out)==3:break
    return out
def select(items,pools,ranking,edges,pages,vec):
    results={}
    for i,x in items.items():
        p=pools[i]
        rows=ranking[i]['A4']
        es=edges[i]
        slides=pages[i.split('-')[0]]
        def pick(mode):
            picked=[]
            remaining=list(rows)
            while remaining and len(picked)<3:
                def priority(r):
                    t=r['text']
                    v=vec['passage: '+t]
                    sim=max((sum(a*b for a,b in zip(v,vec['passage: '+s],strict=True)) for s in picked),default=0)
                    return (0 if mode=='base' else -tier(es[norm(t)]),round(r['base']-0.20*sim,6))
                top=max(remaining,key=priority)
                remaining.remove(top)
                t=top['text']
                if mode=='base' or next_three(picked+[t],es,mode,slides)==picked+[t]:picked.append(t)
            return picked
        results[i]=dict(E0=p['E0'],A2=p['A2'][:3],T2=next_three(p['A2'],es,'strict',slides),
                        A4=pick('base'),T4=pick('strict'),D4=pick('draft'))
    return results
def main():
    data=dataset()
    pools=read(R/'pools.json')
    pages=read(D/'pages.json')
    es,invalid=make_edges(data,pools,pages,read(R/'graph.json'),batches(data,pools),read(OUT/'raw.json'))
    emb=read(R/'embeddings.json')
    results=select(data,pools,read(R/'ranking.json'),es,pages,dict(zip(emb['texts'],emb['values'],strict=True)))
    original=read(R/'auto.json')
    for i,rs in results.items():
        for m in ['E0','A2','A4']:assert rs[m]==original[i][m],(i,m,rs[m],original[i][m])
    write(OUT/'edges.json',es)
    write(OUT/'selected.json',results)
    flat=[e for group in es.values() for e in group.values()]
    stats=dict(invalid=invalid,edges=len(flat),connected=sum(bool(e['via']) for e in flat),
               ruled=sum(bool(e['rule']) for e in flat),counts=dict(Counter(e['relation'] for e in flat)),
               valid=sum('?' not in [e['forward'],e['reverse']] for e in flat),
               agree=sum(e['forward']==e['reverse']!='?' for e in flat))
    print(stats)
    write(OUT/'stats.json',stats)
if __name__=='__main__':main()
