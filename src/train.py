"""Small supervised pilot, GPU Colab. See make_notebook.py."""
import json,random,torch,re,shutil
from pathlib import Path
from transformers import AutoTokenizer,AutoModelForCausalLM,set_seed
from peft import LoraConfig,get_peft_model
from statistics import mean

assert torch.cuda.is_available(),'В Colab выберите бесплатный GPU в настройках среды выполнения'
set_seed(42)
name='Qwen/Qwen2.5-1.5B-Instruct'
tok=AutoTokenizer.from_pretrained(name)
base=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.float16).to('cuda')
model=get_peft_model(base,LoraConfig(r=8,lora_alpha=16,lora_dropout=0.05,target_modules=['q_proj','v_proj'],task_type='CAUSAL_LM'))
model.print_trainable_parameters()
def encode(row):
    task='По материалу составь один вопрос для теста. Верный ответ — '+row['options'][0]+'. Не называй его в вопросе. Выведи только вопрос. Материал — '+row['context']
    x=tok.apply_chat_template([{'role':'user','content':task}],tokenize=True,add_generation_prompt=True)
    y=tok.encode(row['question'],add_special_tokens=False)+[tok.eos_token_id]
    return x,y

def loss(row):
    x,y=encode(row)
    ids=torch.tensor([x+y],device='cuda')
    labels=ids.clone()
    labels[:,:len(x)]=-100
    return model(input_ids=ids,labels=labels,use_cache=False).loss

@torch.no_grad()
def evaluate(rows):
    model.eval()
    return mean(float(loss(row)) for row in rows)

@torch.no_grad()
def predict(rows):
    model.eval()
    result=[]
    for row in rows:
        ids=torch.tensor([encode(row)[0]],device='cuda')
        out=model.generate(input_ids=ids,attention_mask=torch.ones_like(ids),do_sample=False,max_new_tokens=80,pad_token_id=tok.eos_token_id)
        q=tok.decode(out[0,len(ids[0]):],skip_special_tokens=True).strip()
        result.append(dict(**row,generated=q,format_ok=q.endswith('?') and q.count('?')==1,leak=row['options'][0].casefold() in q.casefold()))
    return result

folder=Path('quiz_result')
folder.mkdir(exist_ok=True)
params={k:v for k,v in model.named_parameters() if v.requires_grad}
optimizer=torch.optim.AdamW(params.values(),lr=1e-4)
history=[]
best=float('inf')
for epoch in range(4):
    trainloss=[]
    if epoch:
        model.train()
        random.shuffle(train)
        for i in range(0,len(train),4):
            batch=train[i:i+4]
            optimizer.zero_grad()
            for row in batch:
                l=loss(row)
                assert torch.isfinite(l)
                trainloss.append(l.item())
                (l/len(batch)).backward()
            torch.nn.utils.clip_grad_norm_(list(params.values()),1.0,error_if_nonfinite=True)
            optimizer.step()
    val=evaluate(valid)
    history.append(dict(epoch=epoch,train=mean(trainloss) if trainloss else None,validation=val))
    print(history[-1])
    if val<best:
        best=val
        best_epoch=epoch
        state={k:v.detach().cpu().clone() for k,v in params.items()}
with torch.no_grad():
    for k,v in params.items():v.copy_(state[k])
with model.disable_adapter():
    baseline=evaluate(test)
    before=predict(test)
after=predict(test)
metrics=dict(model=name,seed=42,best_epoch=best_epoch,history=history,test_before=baseline,test_after=evaluate(test),before=before,after=after)
print('Лучшая эпоха',best_epoch,'Test loss',baseline,'→',metrics['test_after'])
for a,b in zip(before,after):print(a['generated'],'→',b['generated'])
(folder/'results.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2))
model.save_pretrained(folder/'adapter')
tok.save_pretrained(folder/'adapter')
shutil.make_archive('quiz_result','zip',folder)
