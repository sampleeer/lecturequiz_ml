"""Blind, independent three-way verification of each option with a local model."""
import os,hashlib,shutil,sys
from sources import *
os.environ['HF_HUB_OFFLINE']='1'
def prompt(q,option,quote):
    return f"""Проверь единственный предложенный ответ по фрагменту лекции. Верни одну букву.
A — ответ верный и подтверждается материалом.
B — ответ неверный, противоречит материалу.
C — информации недостаточно или ответ неоднозначен.
Лекция: {quote}
Вопрос: {q}
Предложенный ответ: {option}
Оценка:"""
def batch():
    tasks=json.loads(Path('review.html').read_text().split('const source=',1)[1].split(', $=x=>',1)[0])['tasks']['full']
    return {r['id']:[prompt(r['q'],a,r['quote']) for a in r['options']] for r in tasks}
def sig(data):return hashlib.sha256(json.dumps(data,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
def run():
    from mlx_lm import load as model_load
    import mlx.core as mx
    mx.random.seed(42)
    mx.set_cache_limit(32*1024**2)
    jobs=batch()
    digest=hashlib.sha256()
    with Path('../model/model.safetensors').open('rb') as f:
        for chunk in iter(lambda:f.read(2**20),b''):digest.update(chunk)
    path=Path('judgments.json')
    res=load(path) if path.exists() else dict(signature=sig(jobs),model=digest.hexdigest(),results={})
    assert res['signature']==sig(jobs) and res['model']==digest.hexdigest()
    model,tok=model_load('../model')
    letters=[tok.encode(x,add_special_tokens=False) for x in 'ABC']
    assert all(len(v)==1 for v in letters)
    ids=mx.array([v[0] for v in letters])
    for key,inputs in jobs.items():
        if key in res['results']:continue
        if shutil.disk_usage('.').free<3*1024**3:raise RuntimeError('Мало места для подкачки')
        probs=[]
        for question in inputs:
            ts=tok.apply_chat_template([dict(role='user',content=question)],tokenize=True,add_generation_prompt=True)
            hidden=model.model(mx.array([ts]))[:,-1:,:]
            project=getattr(model,'lm_head',model.model.embed_tokens.as_linear)
            out=project(hidden)[0,-1,ids].astype(mx.float32)
            probs.append([round(x,6) for x in mx.softmax(out).tolist()])
        res['results'][key]=probs
        tmp=path.with_suffix('.tmp');dump(tmp,res);tmp.replace(path)
        print(key,len(jobs),flush=True)
if __name__=='__main__':run()
