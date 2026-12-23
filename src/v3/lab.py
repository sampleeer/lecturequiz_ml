"""LectureQuiz v3. Standalone GPU experiment. No external logging."""
import os,random,json,hashlib,time,shutil,gc,sys,subprocess
from pathlib import Path
os.environ.update(TOKENIZERS_PARALLELISM='false',USE_TF='0',USE_FLAX='0',HF_HUB_DISABLE_XET='1')
import torch
import torch.nn.functional as F
from transformers import (AutoTokenizer,AutoModel,AutoModelForCausalLM,BitsAndBytesConfig,set_seed)
from peft import get_peft_model,LoraConfig,prepare_model_for_kbit_training
assert torch.cuda.is_available(),'Нужна среда GPU'
set_seed(42)
out=Path('lecture_v3');out.mkdir(exist_ok=True)
def write(name,obj):
    (out/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2))
def clear():
    gc.collect()
    torch.cuda.empty_cache()
embed='intfloat/multilingual-e5-small'
erev='614241f622f53c4eeff9890bdc4f31cfecc418b3'
name='Qwen/Qwen2.5-7B-Instruct'
rev='a09a35458c702b33eeacc393d103063234e8bc28'
meta=dict(python=sys.version,device=torch.cuda.get_device_name(),model=name,revision=rev,encoder=embed,encoder_revision=erev,seed=42,sha256=hashlib.sha256(json.dumps([tasks,cards],sort_keys=True).encode()).hexdigest())
print(meta,flush=True)
write('meta.json',meta)
(out/'pip.txt').write_bytes(subprocess.check_output([sys.executable,'-m','pip','list','--format=freeze']))
def retrieve():
    tok=AutoTokenizer.from_pretrained(embed,revision=erev)
    enc=AutoModel.from_pretrained(embed,revision=erev).to('cuda').eval()
    @torch.no_grad()
    def vectors(texts):
        inp=tok(texts,padding=True,truncation=True,max_length=256,return_tensors='pt').to('cuda')
        h=enc(**inp).last_hidden_state
        return F.normalize((h*inp.attention_mask[:,:,None]).sum(1),dim=1)
    scores=(vectors(['query: '+c['query'] for c in cards])@vectors(['passage: '+c['quote'] for c in cards]).T).cpu()
    write('scores.json',scores.tolist())
    for i,c in enumerate(cards):
        ranks=[cards[int(k)]['id'] for k in scores[i].argsort(descending=True) if cards[int(k)]['lecture']==c['lecture']]
        c['e5']=ranks
        c['hybrid']=sorted(ranks,key=lambda k:sum(c[m].index(k) for m in ['word','char','e5']))
    write('retrieval.json',cards)
    print('top1',[(m,sum(c[m][0]==c['id'] for c in cards)) for m in ['word','char','e5','hybrid']],flush=True)
retrieve()
clear()
tokenizer=AutoTokenizer.from_pretrained(name,revision=rev,padding_side='left')
tokenizer.pad_token=tokenizer.eos_token
quant=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type='nf4',bnb_4bit_use_double_quant=True,bnb_4bit_compute_dtype=torch.float16)
base=AutoModelForCausalLM.from_pretrained(name,revision=rev,quantization_config=quant,device_map={'':0},torch_dtype=torch.float16,attn_implementation='sdpa')
base.config.use_cache=False
base=prepare_model_for_kbit_training(base,use_gradient_checkpointing=True,gradient_checkpointing_kwargs={'use_reentrant':False})
model=get_peft_model(base,LoraConfig(r=8,lora_alpha=16,target_modules=['q_proj','v_proj'],lora_dropout=0.05,task_type='CAUSAL_LM'))
model.print_trainable_parameters()
def prompt(p):
    return tokenizer.apply_chat_template([dict(role='user',content=p)],tokenize=False,add_generation_prompt=True)
def encode(t):
    x=tokenizer.encode(prompt(t[3]),add_special_tokens=False)
    y=tokenizer.encode(t[4],add_special_tokens=False)+[tokenizer.eos_token_id]
    return x+y,[-100]*len(x)+y
def loss(batch):
    n=max(len(x) for x,y in batch)
    def padded(j,v):return torch.tensor([pair[j]+[v]*(n-len(pair[j])) for pair in batch],device='cuda')
    ids=padded(0,tokenizer.pad_token_id)
    mask=torch.tensor([[1]*len(x)+[0]*(n-len(x)) for x,_ in batch],device='cuda')
    return model(input_ids=ids,attention_mask=mask,labels=padded(1,-100),use_cache=False).loss
datasets={s:[encode(t) for t in tasks if t[1]==s] for s in ['train','valid','test']}
@torch.no_grad()
def evaluate(split):
    model.eval()
    return sum(loss([r]).item() for r in datasets[split])/len(datasets[split])
lookup={c['id']:c for c in cards}
@torch.no_grad()
def questions(label):
    model.eval()
    rows=[]
    for c in cards:
        if c['split']!='test':continue
        for source in ['none','hybrid','oracle']:
            k={'none':None,'hybrid':c['hybrid'][0],'oracle':c['id']}[source]
            ctx=lookup[k]['quote'] if k else ''
            rows.append(dict(id=c['id'],model=label,source=source,page_id=k,prompt=task(c,ctx)))
    for i in range(0,len(rows),5):
        group=rows[i:i+5]
        inp=tokenizer([prompt(r['prompt']) for r in group],return_tensors='pt',padding=True,add_special_tokens=False).to('cuda')
        seq=model.generate(**inp,do_sample=False,max_new_tokens=88,use_cache=True,pad_token_id=tokenizer.pad_token_id)
        for r,q in zip(group,tokenizer.batch_decode(seq[:,inp.input_ids.shape[1]:],skip_special_tokens=True)):
            r['question']=q.strip()
        write(label+'.json',rows)
    print(label,'generated',len(rows),flush=True)
train=datasets['train']
params={k:v for k,v in model.named_parameters() if v.requires_grad}
optimizer=torch.optim.AdamW(params.values(),lr=8e-5)
history=[]
best=float('inf')
# No held-out generation until the checkpoint is selected.
for epoch in range(3):
    start=time.time()
    trainloss=[]
    if epoch:
        model.train()
        random.shuffle(train)
        for i in range(0,len(train),8):
            optimizer.zero_grad(set_to_none=True)
            group=train[i:i+8]
            for j in range(0,len(group),2):
                batch=group[j:j+2]
                l=loss(batch)
                assert torch.isfinite(l)
                trainloss.append(l.item())
                (l*len(batch)/len(group)).backward()
            torch.nn.utils.clip_grad_norm_(list(params.values()),1.0,error_if_nonfinite=True)
            optimizer.step()
            if i%80==0:print(epoch,i,trainloss[-1],flush=True)
    val=evaluate('valid')
    history.append(dict(epoch=epoch,validation=val,train=sum(trainloss)/len(trainloss) if trainloss else None,seconds=time.time()-start))
    print(history[-1],flush=True)
    write('history.json',history)
    if val<best:
        best=val
        best_epoch=epoch
        state={k:v.detach().cpu().clone() for k,v in params.items()}
        model.save_pretrained(out/'adapter')
with torch.no_grad():
    for k,v in params.items():v.copy_(state[k])
with model.disable_adapter():
    before=evaluate('test')
    questions('base')
after=evaluate('test')
questions('selected')
write('metrics.json',dict(before=before,after=after,best_epoch=best_epoch))
print('test',before,after,'best epoch',best_epoch)
shutil.make_archive('lecture_v3','zip',out)
