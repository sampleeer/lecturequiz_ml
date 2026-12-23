"""Filter the frozen baseline by deterministic alias/version checks only."""
from combine import by_name
from typed_graph import link,norm,read,write,OUT,R,D,dataset

def protect(key,slides,ranking,vectors):
    rules={norm(r['text']):dict(rule=link(key,r['text'],slides)) for r in ranking}
    return by_name(slides,ranking,rules,vectors,False,'R4')

def run():
    emb=read(R/'embeddings.json')
    vec=dict(zip(emb['texts'],emb['values'],strict=True))
    pages=read(D/'pages.json')
    rows=read(R/'ranking.json')
    return {i:protect(x['answer'],pages[i.split('-')[0]],rows[i]['A4'],vec) for i,x in dataset().items()}

if __name__=='__main__':
    result=run()
    for i,ts in result.items():print(i,' | '.join(ts))
    write(OUT/'rules_only.json',result)
