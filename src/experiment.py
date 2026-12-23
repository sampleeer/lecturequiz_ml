import json,csv
from pathlib import Path
from engine import Search,extract

def save(path,data):
    Path(path).write_text(json.dumps(data,ensure_ascii=False,indent=2))

def measure(pages,bank):
    results={}
    rows=[]
    for mode in ('word','char'):
        indexes=[Search(doc,mode) for doc in pages]
        ranks=[]
        for l,p,q,*rest in bank:
            if rest[-1]!=0: continue
            ranking=indexes[l].rank(q)
            rank=ranking.index(p-1)+1
            ranks.append(rank)
            rows.append([mode,l+1,q,p,rank,*[i+1 for i in ranking[:3]]])
        for name,subset in [('Николенко',ranks[:12]),('Ефимова',ranks[12:]),('Все',ranks)]:
            results[mode+' '+name]=dict(n=len(subset),hit1=subset.count(1),hit3=sum(r<=3 for r in subset),mrr=round(sum(1/r for r in subset)/len(subset),3))
    with open('ranking.csv','w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f).writerows([['method','file_id','query','page','rank','top1','top2','top3'],*rows])
    save('metrics.json',results)
    print(results)
