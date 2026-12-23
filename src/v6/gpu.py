import os
os.environ.update(TOKENIZERS_PARALLELISM='false',USE_TF='0',USE_FLAX='0',HF_HUB_DISABLE_XET='1')
import torch,zipfile,subprocess,sys
from transformers import AutoTokenizer,AutoModelForCausalLM,BitsAndBytesConfig,set_seed
assert torch.cuda.is_available(),'Выберите среду GPU'
set_seed(42)
pins={'Qwen/Qwen3-4B-Instruct-2507':'cdbee75f17c01a7cc42f958dc650907174af0554','Qwen/Qwen2.5-1.5B-Instruct':'989aa7980e4cf806f80c7fef2b1adb7bc71aa306'}
def model(name):
    rev=pins[name]
    bits=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type='nf4',bnb_4bit_use_double_quant=True,bnb_4bit_compute_dtype=torch.float16)
    return (AutoTokenizer.from_pretrained(name,revision=rev,padding_side='left'),
        AutoModelForCausalLM.from_pretrained(name,revision=rev,quantization_config=bits,device_map={'':0},dtype=torch.float16,attn_implementation='sdpa').eval())
(t1,m1),(t2,m2)=map(model,pins)
def tokens(t,questions):
    messages=[t.apply_chat_template([dict(role='user',content=q)],tokenize=False,add_generation_prompt=True) for q in questions]
    return t(messages,return_tensors='pt',padding=True,add_special_tokens=False).to('cuda')
@torch.inference_mode()
def generate(questions):
    x=tokens(t1,questions)
    y=m1.generate(**x,max_new_tokens=310,do_sample=False,pad_token_id=t1.pad_token_id)
    return t1.batch_decode(y[:,x.input_ids.shape[1]:],skip_special_tokens=True)
@torch.inference_mode()
def judge(questions):
    ids=[t2.encode(a,add_special_tokens=False) for a in 'ABC']
    assert all(len(i)==1 for i in ids)
    scores=m2(**tokens(t2,questions),logits_to_keep=1,use_cache=False).logits[:,-1,[i[0] for i in ids]]
    return ['ABC'[i] for i in scores.argmax(-1).cpu().tolist()]
result=run_study(slides,generate,judge,'run6',pins)
with zipfile.ZipFile('lecture_v6_gpu.zip','w',zipfile.ZIP_DEFLATED) as z:
    for name in ('progress.json','experiment.json'):z.write('run6/'+name,name)
    z.writestr('pip.txt',subprocess.check_output([sys.executable,'-m','pip','list','--format=freeze']))
    z.writestr('device.txt',torch.cuda.get_device_name())
from google.colab import files
files.download('lecture_v6_gpu.zip')
