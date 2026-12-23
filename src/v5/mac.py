"""Generate fixed-answer and whole-item drafts locally with resumable results."""
import os,sys,time,subprocess
from pathlib import Path
from prompts import *
from sources import load as read,dump
root=Path(__file__).resolve().parent
os.chdir(root)
os.environ['HF_HUB_OFFLINE']='1'
def model4():
    import shutil
    if shutil.disk_usage(root).free<6*1024**3:raise RuntimeError('Мало свободного места для подкачки. Используйте ноутбук Colab.')
    from mlx_lm import load
    name='mlx-community/Qwen3-4B-Instruct-2507-4bit'
    files=read('models.json')[name]['files']
    for f,info in files.items():
        p=Path('weights')/f
        if not p.exists() or p.stat().st_size!=info['size']:raise RuntimeError('Сначала python3 fetch.py')
    return load('weights')
def gen(model,tok,user,limit):
    from mlx_lm import generate
    from mlx_lm.sample_utils import make_sampler
    p=tok.apply_chat_template([dict(role='user',content=user)],tokenize=False,add_generation_prompt=True)
    return generate(model,tok,prompt=p,max_tokens=limit,sampler=make_sampler(temp=0)).strip()
def run():
    data=read('study.json')
    import mlx.core as mx
    mx.random.seed(42)
    if '--v4' in sys.argv:
        sys.path.insert(0,str(root.parent/'v4'))
        from local import load_student
        from common import prompt
        model,tok=load_student('../model',False)
        os.chdir(root)
        todo=[(r['id']+'/v4',prompt(r),65) for r in data['fixed']]
        todo+=[(r['id']+'/prompt',fixed(r),85) for r in data['fixed']]
        label='v4'
    else:
        model,tok=model4()
        todo=tasks(data,[2])
        label='q4'
    path=Path(label+'.json')
    result=read(path) if path.exists() else dict(fingerprint=sha(todo),raw={})
    assert result['fingerprint']==sha(todo)
    t=time.time()
    for i,(uid,user,limit) in enumerate(todo):
        if uid in result['raw']:continue
        output=gen(model,tok,user,limit)
        result['raw'][uid]=output
        tmp=path.with_suffix('.tmp')
        dump(tmp,result);tmp.replace(path)
        print(i+1,uid,round(time.time()-t),len(output),flush=True)
if __name__=='__main__':run()
