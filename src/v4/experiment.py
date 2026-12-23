import os,sys,subprocess,time,gc,shutil
from pathlib import Path
os.environ.update(TOKENIZERS_PARALLELISM='false',USE_TF='0',USE_FLAX='0',HF_HUB_DISABLE_XET='1')
import torch
from transformers import AutoTokenizer,AutoModelForCausalLM,BitsAndBytesConfig,set_seed
from peft import get_peft_model,LoraConfig,prepare_model_for_kbit_training
assert torch.cuda.is_available(),'Нужен GPU'
set_seed(42)
out=Path('lecture_v4');out.mkdir(exist_ok=True)
def write(name,obj):
    tmp=out/(name+'.tmp')
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2))
    tmp.replace(out/name)
def digest(obj):return hashlib.sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()
teacher='Qwen/Qwen2.5-7B-Instruct'
student='Qwen/Qwen2.5-1.5B-Instruct'
revs={teacher:'a09a35458c702b33eeacc393d103063234e8bc28',student:'989aa7980e4cf806f80c7fef2b1adb7bc71aa306'}
meta=dict(data=digest(data),models=revs,seed=42,device=torch.cuda.get_device_name(),python=sys.version)
write('meta.json',meta)
(out/'pip.txt').write_bytes(subprocess.check_output([sys.executable,'-m','pip','list','--format=freeze']))
print(meta,flush=True)
def load(name):
    t=AutoTokenizer.from_pretrained(name,revision=revs[name],padding_side='left')
    t.pad_token=t.eos_token
    bnb=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type='nf4',bnb_4bit_use_double_quant=True,bnb_4bit_compute_dtype=torch.float16)
    m=AutoModelForCausalLM.from_pretrained(name,revision=revs[name],quantization_config=bnb,device_map={'':0},torch_dtype=torch.float16,attn_implementation='sdpa')
    return t,m
def chat(t,s):return t.apply_chat_template([dict(role='user',content=s)],tokenize=False,add_generation_prompt=True)
example='Отрывок: В задаче регрессии предсказывают непрерывную величину.\nОтвет: регрессии\nВопрос: В какой задаче обучения с учителем целевая величина непрерывна?\n\n'
@torch.no_grad()
def generate(t,m,rows,teach=False):
    m.eval()
    prompts=[chat(t,prompt(r).replace('Раздел: ',example+'Раздел: ',1) if teach else prompt(r)) for r in rows]
    x=t(prompts,return_tensors='pt',padding=True,add_special_tokens=False).to('cuda')
    y=m.generate(**x,do_sample=False,max_new_tokens=65,use_cache=True,pad_token_id=t.pad_token_id)
    return [re.sub('^Вопрос: *','',s.strip(),flags=re.I) for s in t.batch_decode(y[:,x.input_ids.shape[1]:],skip_special_tokens=True)]
def teach():
    records=data['train']+data['valid']
    checkpoint=out/'teacher.json'
    if checkpoint.exists():
        prior=json.loads(checkpoint.read_text())
        if [r['id'] for r in prior]==[r['id'] for r in records]:records=prior
    todo=[r for r in records if 'teacher' not in r]
    if todo:
        t,m=load(teacher)
        for i in range(0,len(todo),16):
            group=todo[i:i+16]
            for r,q in zip(group,generate(t,m,group,True)):r['teacher']=q
            write('teacher.json',records)
            if i%64==0:print('Teacher',min(i+16,len(todo)),len(todo),flush=True)
    split=len(data['train'])
    train=dataset(records[:split]);valid=dataset(records[split:])
    assert train and valid
    write('train.json',train);write('valid.json',valid)
    print('Accepted',len(train),len(valid),flush=True)
    return train,valid
train,valid=teach()
gc.collect();torch.cuda.empty_cache()
shutil.make_archive('teacher_v4','zip',out)
