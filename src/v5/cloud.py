import os,sys,time,subprocess,zipfile
from pathlib import Path
os.environ.update(TOKENIZERS_PARALLELISM='false',USE_TF='0',USE_FLAX='0',HF_HUB_DISABLE_XET='1')
import torch
from transformers import AutoTokenizer,AutoModelForCausalLM,BitsAndBytesConfig,set_seed
assert torch.cuda.is_available(),'Нужен GPU'
set_seed(42)
name='Qwen/Qwen3-8B'
todo=tasks(data,[0,1])
fingerprint=sha([revision,todo])
out=Path('generation5.json')
rows=json.loads(out.read_text()) if out.exists() else {}
if rows:assert rows['fingerprint']==fingerprint
else:rows=dict(model=name,revision=revision,fingerprint=fingerprint,device=torch.cuda.get_device_name(),python=sys.version,raw={})
print(rows['device'],len(todo),fingerprint,flush=True)
tok=AutoTokenizer.from_pretrained(name,revision=revision,padding_side='left')
bits=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type='nf4',bnb_4bit_use_double_quant=True,bnb_4bit_compute_dtype=torch.float16)
model=AutoModelForCausalLM.from_pretrained(name,revision=revision,quantization_config=bits,device_map={'':0},dtype=torch.float16,attn_implementation='sdpa').eval()
def generate(batch):
    prompts=[tok.apply_chat_template([dict(role='user',content=q)],tokenize=False,add_generation_prompt=True,enable_thinking=False) for _,q,_ in batch]
    x=tok(prompts,return_tensors='pt',padding=True,add_special_tokens=False).to('cuda')
    with torch.inference_mode():
        y=model.generate(**x,do_sample=False,max_new_tokens=batch[0][2],use_cache=True,pad_token_id=tok.pad_token_id)
    return tok.batch_decode(y[:,x.input_ids.shape[1]:],skip_special_tokens=True)
t=time.time()
for limit in [85,285]:
    left=[row for row in todo if row[2]==limit and row[0] not in rows['raw']]
    for i in range(0,len(left),10):
        group=left[i:i+10]
        for (uid,_,_),s in zip(group,generate(group)):rows['raw'][uid]=s.strip()
        tmp=out.with_suffix('.tmp')
        tmp.write_text(json.dumps(rows,ensure_ascii=False,indent=2));tmp.replace(out)
        print('Ready',len(rows['raw']),len(todo),round(time.time()-t),flush=True)
assert len(rows['raw'])==len(todo)
with zipfile.ZipFile('lecture_v5.zip','w',zipfile.ZIP_DEFLATED) as z:
    z.write(out);z.writestr('pip.txt',subprocess.check_output([sys.executable,'-m','pip','list','--format=freeze']))
from google.colab import files
files.download('lecture_v5.zip')
