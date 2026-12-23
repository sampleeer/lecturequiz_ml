"""Generate draft questions with the PEFT adapter from this experiment on Apple Silicon."""
import argparse,hashlib,json,os,subprocess,re,tempfile,zipfile
from pathlib import Path
from validate import inputs,verify
from common import package,prompt,issues
os.environ['HF_HUB_OFFLINE']='1'
os.chdir(Path(__file__).resolve().parent)

def load_student(model_path,base):
    import mlx.core as mx
    from mlx_lm import load
    from mlx_lm.tuner.lora import LoRALinear
    mx.random.seed(42)
    model,tok=load(model_path)
    if base:return model,tok
    with zipfile.ZipFile('lecture_v4.zip') as archive,tempfile.TemporaryDirectory() as work:
        cfg=json.loads(archive.read('adapter/adapter_config.json'))
        assert cfg['base_model_name_or_path']=='Qwen/Qwen2.5-1.5B-Instruct'
        assert set(cfg['target_modules'])=={'q_proj','v_proj'} and not cfg.get('use_rslora')
        path=Path(work)/'adapter.safetensors'
        path.write_bytes(archive.read('adapter/adapter_model.safetensors'))
        params=mx.load(str(path))
        scale=cfg['lora_alpha']/cfg['r']
        assert len(params)==len(model.layers)*4
        for i,layer in enumerate(model.layers):
            for target in ['q_proj','v_proj']:
                key=f'base_model.model.model.layers.{i}.self_attn.{target}.lora_'
                orig=getattr(layer.self_attn,target)
                wrapped=LoRALinear.from_base(orig,r=cfg['r'],scale=scale)
                a,b=(params.pop(key+x+'.weight').T for x in 'AB')
                assert a.shape==wrapped.lora_a.shape and b.shape==wrapped.lora_b.shape
                wrapped.lora_a,wrapped.lora_b=a,b
                setattr(layer.self_attn,target,wrapped)
        assert not params
        mx.eval(model.parameters())
    model.eval()
    return model,tok

def choose(query,data):
    script="const a=require('./demo/engine.js')(require('./base.json'));console.log(JSON.stringify(a.parse(process.argv[1])))"
    req=json.loads(subprocess.check_output(['node','-e',script,'--',query]))
    candidates=[r for r in data['train']+data['valid'] if r['lecture']==req['lecture']]
    if not candidates or not 1<=req['count']<=len(candidates) or not 0<=req['seed']<=999999999:
        raise ValueError(f'Проверьте лекцию и вариант. В выбранной лекции доступно {len(candidates)} фрагментов.')
    edited=json.loads(Path('anchors.json').read_text())
    for i,r in enumerate(candidates):
        if r['id'] in edited:
            ans,*wrong=edited[r['id']]
            assert ans in r['quote']
            candidates[i]=dict(r,answer=ans,wrong=wrong)
    checked=Path('verification.json')
    exact={r['id'] for r in json.loads(checked.read_text()) if r['exact'] and r['rank']<=3}
    def order(r):
        return (r['id'] not in edited,(r['id'] not in edited and r['id'] not in exact),hashlib.sha256(f"{req['seed']}/{r['id']}".encode()).digest())
    selected=[];rest=[];seen=set()
    for r in sorted(candidates,key=order):
        if r['page'] in seen:rest.append(r)
        else:selected.append(r);seen.add(r['page'])
    return req,(selected+rest)[:req['count']]

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('query')
    parser.add_argument('--base',action='store_true')
    parser.add_argument('--out',type=Path,default=Path('drafts.json'))
    args=parser.parse_args()
    data=inputs()
    if not args.base:verify(data)
    req,rows=choose(args.query,data)
    from mlx_lm import generate
    from mlx_lm.sample_utils import make_sampler
    model,tok=load_student('../model',args.base)
    items=[]
    for r in rows:
        msg=tok.apply_chat_template([dict(role='user',content=prompt(r))],tokenize=False,add_generation_prompt=True)
        s=generate(model,tok,prompt=msg,max_tokens=65,sampler=make_sampler(temp=0)).strip()
        q=re.sub('^Вопрос: *','',s,flags=re.I)
        item=dict(**package(r,q,'mlx-base' if args.base else 'mlx-v4'),errors=issues(q,r))
        items.append(item)
        print(r['id'],q,item['errors'],flush=True)
    args.out.write_text(json.dumps(dict(request=req,items=items),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
