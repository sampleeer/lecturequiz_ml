import os,sys,time
from pipeline import *
os.environ['HF_HUB_OFFLINE']='1'
def solver():
    from mlx_lm import load
    import mlx.core as mx
    mx.random.seed(42)
    model,tok=load('../model')
    ids=[tok.encode(x,add_special_tokens=False) for x in 'ABCDX']
    assert all(len(i)==1 for i in ids)
    def score(q,options,quote):
        ps=[];votes=[]
        for k in range(4):
            order=[(k+i)%4 for i in range(4)]+[4]
            prompt=solver_prompt(q,[options[i] for i in order[:4]],quote)
            text=tok.apply_chat_template([dict(role='user',content=prompt)],tokenize=True,add_generation_prompt=True)
            logits=model(mx.array([text]))[0,-1,mx.array([i[0] for i in ids])].astype(mx.float32)
            p=mx.softmax(logits).tolist()
            ps.append([round(p[order.index(j)],6) for j in range(5)])
            votes.append(order[p.index(max(p))])
        return dict(fingerprint=sha([q,options,quote]),votes=votes,p=ps)
    return score
def run(rows,path):
    votes=read(path) if path.exists() else {}
    score=None
    t=time.time()
    for i,r in enumerate(rows):
        if r['errors']:continue
        k=r['uid']
        if k not in votes:
            if score is None:score=solver()
            votes[k]=score(r['q'],r['options'],r['quote'])
            tmp=path.with_suffix('.tmp')
            dump(tmp,votes);tmp.replace(path)
        res=grade(r,votes[k])
        print(i,k,res['hits'],round(time.time()-t),flush=True)
    if not path.exists():dump(path,votes)
    return votes
if __name__=='__main__':
    source=sys.argv[1]
    run(build(read('study.json'),source),Path('votes-'+source+'.json'))
