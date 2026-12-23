"""Extract and retrieve answers locally without providing the key to either model."""
import json,re,sys,os
from pathlib import Path
from validate import inputs,verify
from common import norm
import torch
from transformers import AutoModelForQuestionAnswering,AutoTokenizer
from rank import embed
torch.set_num_threads(2)
torch.manual_seed(42)
data=inputs()
allrows=sum(data.values(),[])
pool={r['id']:r for r in allrows}

def reference_by_lecture():
    by={}
    for r in allrows:
        by.setdefault(r['lecture'],[]).append(r)
    return {k:sorted(v,key=lambda x:(x['page'],x['id'])) for k,v in by.items()}

by=reference_by_lecture()
def clean(s):return re.sub(r'[^а-яa-z0-9]+',' ',norm(s)).strip()

@torch.no_grad()
def extract(tasks):
    tok=AutoTokenizer.from_pretrained('qa',local_files_only=True,use_fast=True)
    model=AutoModelForQuestionAnswering.from_pretrained('qa',local_files_only=True).eval()
    result=[]
    for i in range(0,len(tasks),8):
        batch=tasks[i:i+8]
        x=tok([q for q,d in batch],[d for q,d in batch],return_offsets_mapping=True,return_tensors='pt',padding=True)
        offsets=x.pop('offset_mapping')
        assert x.input_ids.shape[1]<=512
        y=model(**x)
        for j,(q,doc) in enumerate(batch):
            start,end=y.start_logits[j],y.end_logits[j]
            context=torch.tensor([k==1 for k in x.sequence_ids(j)])
            n=len(context)
            dist=torch.arange(n)[None,:]-torch.arange(n)[:,None]
            ok=(dist>=0)&(dist<16)&context[:,None]&context[None,:]
            score=(start[:,None]+end[None,:]).masked_fill(~ok,float('-inf'))
            a,b=divmod(score.argmax().item(),n)
            result.append(doc[int(offsets[j,a,0]):int(offsets[j,b,1])])
    return result

def evaluate(examples):
    idx={k:i for i,k in enumerate(pool)}
    docs=embed([r['quote'] for r in allrows])
    qvec=embed([r['question'] for r in examples],'query')
    sims=qvec@docs.T
    results=[];tasks=[]
    for i,e in enumerate(examples):
        row=pool[e['id']]
        group=by[row['lecture']]
        order=sorted(group,key=lambda r:-float(sims[i,idx[r['id']]]))
        # Same context window across conditions, regardless of the question.
        first=max(0,min(group.index(row)-1,len(group)-4))
        window=group[first:first+4]
        context='\n'.join(r['quote'] for r in window)
        tasks.append((e['question'],context))
        results.append(dict(id=e['id'],origin=e['origin'],rank=order.index(row)+1,
            top=order[0]['id'],context=[r['id'] for r in window]))
    for result,span in zip(results,extract(tasks)):
        a=pool[result['id']]['answer']
        result.update(span=span,exact=clean(span)==clean(a))
    return results

if __name__=='__main__':
    if '--reference' in sys.argv:
        questions=json.loads(Path('references.json').read_text())
        examples=[dict(id=r['id'],question=questions[r['id']],origin='reference') for r in data['test']]
        filename='reference_check.json'
    elif '--control' in sys.argv:
        examples=[dict(id=r['id'],question='Каков правильный ответ?',origin='empty') for r in data['test']]
        filename='control.json'
    else:
        run=verify(data)
        examples=run['before']+run['after']+run['train']+run['valid']
        filename='verification.json'
    results=evaluate(examples)
    for k in sorted({r['origin'] for r in results}):
        rows=[r for r in results if r['origin']==k]
        print(k,len(rows),'exact',sum(r['exact'] for r in rows),'rank1',sum(r['rank']==1 for r in rows))
    Path(filename).write_text(json.dumps(results,indent=2,ensure_ascii=False))
