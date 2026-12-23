"""Full-page retrieval. Raw PDFs and text stay on this machine."""
import os,json,hashlib,sys,csv
from pathlib import Path
from lexical import Search
os.chdir(Path(__file__).resolve().parent)
source=Path('../corpus.json')
cards=json.loads(Path('cards.json').read_text())
bank=json.loads(Path('bank.json').read_text())
if not source.exists():sys.exit('Сначала извлеките PDF в ../corpus.json')
pages=json.loads(source.read_text())
assert len(pages)==len(bank['lectures'])
for c in cards:
    assert c['quote'] in pages[list(bank['lectures']).index(c['lecture'])][c['page']-1]
import torch
from transformers import AutoModel,AutoTokenizer
import torch.nn.functional as F
os.environ['HF_HUB_OFFLINE']='1'
dev='cpu'
torch.set_num_threads(2)
tok=AutoTokenizer.from_pretrained('e5',local_files_only=True)
model=AutoModel.from_pretrained('e5',local_files_only=True).to(dev).eval()
@torch.no_grad()
def encode(items):
    order=sorted(range(len(items)),key=lambda i:len(items[i]))
    vec=[None]*len(order)
    for k in range(0,len(order),12):
        batch=order[k:k+12]
        token=tok([items[j] for j in batch],return_tensors='pt',truncation=True,max_length=256,padding=True).to(dev)
        mask=token.attention_mask[:,:,None]
        emb=model(**token).last_hidden_state
        for j,t in zip(batch,F.normalize((emb*mask).sum(1),dim=1).cpu()):vec[j]=t
    return torch.stack(vec)
reports=[]
for l,docs in zip(bank['lectures'],pages):
    qs=[c for c in cards if c['lecture']==l]
    indexes={m:Search(docs,m) for m in ['word','char']}
    dv=encode(['passage: '+d for d in docs])
    for kind in ['question','query']:
        sims=encode(['query: '+c[kind] for c in qs])@dv.T
        for i,c in enumerate(qs):
            rank={m:idx.rank(c[kind]) for m,idx in indexes.items()}
            rank['e5']=sims[i].argsort(descending=True).tolist()
            rank['hybrid']=sorted(rank['e5'],key=lambda x:sum(rank[m].index(x) for m in rank))
            reports.append(dict(id=c['id'],split=c['split'],page=c['page'],kind=kind,
                 ranks={m:a.index(c['page']-1)+1 for m,a in rank.items()},
                 top3={m:[p+1 for p in a[:3]] for m,a in rank.items()}))
    print(l,len(docs),flush=True)
Path('full_search.json').write_text(json.dumps(dict(corpus_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),device=dev,rows=reports),indent=2))
