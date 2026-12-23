"""Exploratory controls on the saved candidates. No new generation."""
from rank import build,read,rank,items,write,R,canon,BASE,json

def main():
    emb=read('embeddings.json')
    v=dict(zip(emb['texts'],emb['values'],strict=True))
    marks={(r['id'],r['text']):r['grade'] for r in json.loads((BASE/'review.json').read_text())}
    ablations={}
    for i,p in build().items():
        x=items()[i]
        trials={'E3_first3':[c['text'] for c in p['E3'][:3]],
                'E4_no_bonus':rank(p['E4'],x,v,False)['selected'],
                'E4_no_E1':rank(p['E2']+p['E3'][:6],x,v,True)['selected'],
                'E4_no_graph':rank(p['E1'][:3]+p['E3'][:6],x,v,False)['selected']}
        for method,ds in trials.items():
            g=''.join(marks[i,t] for t in ds)
            ablations.setdefault(method,{})[i]=dict(selected=ds,grades=g,full=int(g=='PPP' and len(set(map(canon,ds+[x['answer']])))==4))
    for k,t in ablations.items():
        print(k,sum(x['grades'].count('P') for x in t.values()),sum(x['full'] for x in t.values()),sum('K' in x['grades'] for x in t.values()))
    write(R/'ablations.json',ablations)
if __name__=='__main__':main()
