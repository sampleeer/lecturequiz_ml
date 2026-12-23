"""Local MLX inference with per-request replay, model identity and raw completions."""
import json,os,hashlib,time,shutil,platform
from pathlib import Path
from importlib.metadata import version
from generate import digest

def pack(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))

def sha(x):
    return hashlib.sha256(pack(x).encode()).hexdigest()

def write(path,x):
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
    temp.replace(path)

class Engine:
    def __init__(self,root,author,judge,replay=False):
        self.root=Path(root)
        self.root.mkdir(exist_ok=True,parents=True)
        self.replay=replay
        self.paths={'author':Path(author),'judge':Path(judge)}
        meta=self.root/'models.json'
        if replay:
            self.info=json.loads(meta.read_text())
        else:
            self.info=dict(versions={k:version(k) for k in ('mlx','mlx-lm','transformers')},
                           python=platform.python_version(),seed=42,temperature=0)
            for k,folder in self.paths.items():
                self.info[k]={p.name:digest(p) for p in sorted(folder.iterdir()) if p.suffix in ('.safetensors','.json','.jinja')}
                if 'model.safetensors' not in self.info[k]:raise ValueError('Нет локальных весов '+k)
            if meta.exists() and self.info!=json.loads(meta.read_text()):
                raise ValueError('Изменились веса или окружение. Задайте новую --out.')
            write(meta,self.info)
        if self.info['author']['model.safetensors']==self.info['judge']['model.safetensors']:
            raise ValueError('Для независимой проверки нужны разные веса.')
        self.path=self.root/'calls.jsonl'
        self.cache={}
        self.used=set()
        self.current=None
        if self.path.exists():
            for line in self.path.read_text().splitlines():
                batch=json.loads(line)
                for job,value in zip(batch['jobs'],batch['values'],strict=True):
                    self.cache[sha(job)]=value

    def load(self,role):
        if self.current==role:return
        os.environ['HF_HUB_OFFLINE']='1'
        import mlx.core as mx
        from mlx_lm import load
        if self.current:
            del self.model,self.tok
            mx.clear_cache()
        mx.random.seed(42)
        mx.set_cache_limit(64*1024**2)
        self.model,self.tok=load(str(self.paths[role].resolve()))
        self.current=role

    def run(self,stage,tasks,limit=160,letters=''):
        role='judge' if letters else 'author'
        jobs=[dict(stage=stage,role=role,id=k,prompt=p,limit=limit,letters=letters,
                   weights=self.info[role]['model.safetensors']) for k,p in tasks.items()]
        self.used.update(sha(j) for j in jobs)
        missing=[j for j in jobs if sha(j) not in self.cache]
        if self.replay and missing:raise ValueError('В журнале нет '+missing[0]['id']+' / '+stage)
        for start in range(0,len(missing),4):
            if shutil.disk_usage(self.root).free<1500*1024**2:raise OSError('Мало свободного места для MLX.')
            batch=missing[start:start+4]
            self.load(role)
            from mlx_lm.generate import batch_generate
            from mlx_lm.sample_utils import make_sampler
            import mlx.core as mx
            tic=time.monotonic()
            tokens=[self.tok.encode(self.tok.apply_chat_template([dict(role='user',content=j['prompt'])],
                     tokenize=False,add_generation_prompt=True),add_special_tokens=False) for j in batch]
            if letters:
                ids=[self.tok.encode(c,add_special_tokens=False) for c in letters]
                if not all(len(i)==1 for i in ids):raise ValueError('Нужны однотокенные метки')
                idx=mx.array([i[0] for i in ids])
                values=[]
                for seq in tokens:
                    scores=self.model(mx.array([seq]))[0,-1,idx].astype(mx.float32)
                    probs=mx.softmax(scores).tolist()
                    values.append(dict(label=letters[probs.index(max(probs))],scores=dict(zip(letters,probs))))
            else:
                values=batch_generate(self.model,self.tok,tokens,max_tokens=limit,sampler=make_sampler(temp=0)).texts
            rec=dict(jobs=batch,values=values,seconds=round(time.monotonic()-tic,3))
            with self.path.open('a') as f:print(pack(rec),file=f,flush=True)
            for job,value in zip(batch,values,strict=True):self.cache[sha(job)]=value
            print(stage,start+len(batch),'/',len(missing),rec['seconds'],flush=True)
        return {j['id']:self.cache[sha(j)] for j in jobs}
