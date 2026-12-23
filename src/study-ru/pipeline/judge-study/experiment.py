"""Rescore exactly the parent study's 438 blind prompts, without invoking Qwen3."""
import argparse, copy, json, os, sys, time, platform, math
from collections import defaultdict
from pathlib import Path
from importlib.metadata import version
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent))
from inference import sha, write, pack
from generate import digest

SPEC=json.loads((ROOT/'gemma.json').read_text())
STAGES=('initial','recheck','baseline')

def frozen():
    groups=defaultdict(list)
    for line in (ROOT.parent/'run/calls.jsonl').read_text().splitlines():
        b=json.loads(line)
        for j,y in zip(b['jobs'],b['values'],strict=True):
            if j['role']!='judge':continue
            arm,kind=j['stage'].split('_')
            slide,ix=j['id'].rsplit('/',1)
            assert j['letters']==('ABC' if kind=='option' else 'ABCDE')
            groups[(arm,slide,kind)].append((int(ix),j,y))
    assert len(groups)==146
    for (arm,k,kind),g in groups.items():
        assert sorted(i for i,_,_ in g)==list(range(4 if kind=='option' else 2))
    ids=list(dict.fromkeys((a,k) for a,k,t in groups))
    assert len(ids)==73
    return {(a,k):[z for kind in ('option','solve') for z in sorted(groups[a,k,kind])] for a,k in ids}

def getlog(path):
    if not path.exists():return {}
    records={}
    for line in path.read_text().splitlines():
        r=json.loads(line)
        key=(r['stage'],r['id'])
        if key in records:raise ValueError('Повтор записи '+str(key))
        records[key]=r
    return records

def validate(record,g):
    if record['jobs_sha']!=sha([j for _,j,_ in g]) or record['model_sha']!=SPEC['files']['model.safetensors']['sha']:
        raise ValueError('Состав заданий или веса изменились.')
    for (_,j,_),v in zip(g,record['values'],strict=True):
        assert set(v['scores'])==set(j['letters']) and abs(sum(v['scores'].values())-1)<1e-5
        assert v['label']==max(j['letters'],key=v['scores'].get)

def run(weights,folder):
    os.environ['HF_HUB_OFFLINE']='1'
    folder.mkdir(exist_ok=True,parents=True)
    jobs=frozen()
    path=folder/'gemma.jsonl'
    records=getlog(path)
    for key,r in records.items():validate(r,jobs[key])
    if len(records)==len(jobs):return
    model_sha=digest(weights/'model.safetensors')
    if model_sha!=SPEC['files']['model.safetensors']['sha']:raise ValueError('Неверные веса')
    import mlx.core as mx
    from mlx_lm import load
    mx.random.seed(42)
    mx.set_cache_limit(64*1024**2)
    model,tok=load(str(weights.resolve()))
    lm=model.language_model
    def encode(p):
        t=tok.apply_chat_template([dict(role='user',content=p)],tokenize=False,add_generation_prompt=True)
        return tok.encode(t,add_special_tokens=False)
    letter_ids={c:tok.encode(c,add_special_tokens=False) for c in 'ABCDE'}
    assert all(len(v)==1 for v in letter_ids.values())
    info=dict(model=SPEC['model'],revision=SPEC['revision'],model_sha=model_sha,letters=letter_ids,
              python=platform.python_version(),versions={k:version(k) for k in ('mlx','mlx-lm','transformers')},
              jobs_sha=sha([j for g in jobs.values() for _,j,_ in g]))
    meta=folder/'environment.json'
    if meta.exists() and json.loads(meta.read_text())!=info:raise ValueError('Новое окружение: задайте другую папку.')
    write(meta,info)

    def score(tokens,letters,cache=None):
        h=lm.model(mx.array([tokens]),cache=cache)[:,-1:,:]
        logits=lm.lm_head(h)[0,0,mx.array([letter_ids[c][0] for c in letters])].astype(mx.float32)
        probs=mx.softmax(logits).tolist()
        assert all(math.isfinite(x) for x in probs)
        return dict(label=letters[probs.index(max(probs))],scores=dict(zip(letters,probs)))

    def group(group_jobs,verify):
        seqs=[encode(j['prompt']) for _,j,_ in group_jobs]
        letters=group_jobs[0][1]['letters']
        n=0
        for parts in zip(*seqs):
            if len(set(parts))!=1:break
            n+=1
        n=min(n,min(map(len,seqs))-2,900)
        if n<1:raise ValueError('Ожидался общий префикс')
        # Cache only identical tokens; each continuation has its own layer offsets.
        cache=lm.make_cache()
        mx.eval(lm.model(mx.array([seqs[0][:n]]),cache=cache))
        results=[]
        diffs=[]
        for full in seqs:
            y=score(full[n:],letters,[copy.copy(c) for c in cache])
            if verify or sorted(y['scores'].values())[-1]-sorted(y['scores'].values())[-2]<0.04:
                ref=score(full,letters)
                diffs.append(dict(delta=max(abs(ref['scores'][c]-y['scores'][c]) for c in letters),
                                  same=y['label']==ref['label']))
                y=ref
            results.append(y)
        return results,diffs

    for ix,((stage,k),g) in enumerate(jobs.items()):
        if (stage,k) in records:continue
        start=time.monotonic()
        x,dx=group(g[:4],ix==0 or ix%15==0)
        y,dy=group(g[4:],ix==0 or ix%15==0)
        row=dict(stage=stage,id=k,jobs_sha=sha([j for _,j,_ in g]),model_sha=model_sha,values=x+y,
                 seconds=round(time.monotonic()-start,3),checks=dx+dy)
        validate(row,g)
        with path.open('a') as f:print(pack(row),file=f,flush=True)
        print(ix+1,len(jobs),stage,k,''.join(z['label'] for z in row['values']),row['seconds'],flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--weights',type=Path,required=True)
    parser.add_argument('--out',type=Path,default=ROOT/'results')
    args=parser.parse_args()
    run(args.weights,args.out)
