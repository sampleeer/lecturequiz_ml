set_seed(42)
tok,base=load(student)
base.config.use_cache=False
base=prepare_model_for_kbit_training(base,use_gradient_checkpointing=True,gradient_checkpointing_kwargs={'use_reentrant':False})
model=get_peft_model(base,LoraConfig(r=8,lora_alpha=16,target_modules=['q_proj','v_proj'],lora_dropout=0.05,task_type='CAUSAL_LM'))
model.print_trainable_parameters()
lookup={r['id']:r for r in data['train']+data['valid']}
def encode(item):
    x=tok.encode(chat(tok,prompt(lookup[item['id']])),add_special_tokens=False)
    y=tok.encode(item['question'],add_special_tokens=False)+[tok.eos_token_id]
    return x+y,[-100]*len(x)+y
def loss(rows):
    n=max(len(x) for x,y in rows)
    def padded(j,v):return torch.tensor([pair[j]+[v]*(n-len(pair[j])) for pair in rows],device='cuda')
    mask=torch.tensor([[1]*len(x)+[0]*(n-len(x)) for x,_ in rows],device='cuda')
    return model(input_ids=padded(0,tok.pad_token_id),attention_mask=mask,labels=padded(1,-100),use_cache=False).loss
@torch.no_grad()
def evaluate():
    model.eval()
    return sum(loss([encode(x)]).item() for x in valid)/len(valid)
params={k:v for k,v in model.named_parameters() if v.requires_grad}
optimizer=torch.optim.AdamW(params.values(),lr=8e-5)
history=[]
best=float('inf')
examples=list(map(encode,train))
for epoch in range(3):
    start=time.time()
    trainloss=[]
    if epoch:
        model.train()
        random.shuffle(examples)
        for i in range(0,len(examples),8):
            optimizer.zero_grad(set_to_none=True)
            group=examples[i:i+8]
            for j in range(0,len(group),4):
                batch=group[j:j+4]
                l=loss(batch)
                assert torch.isfinite(l)
                trainloss.append(l.item())
                (l*len(batch)/len(group)).backward()
            torch.nn.utils.clip_grad_norm_(list(params.values()),1.0,error_if_nonfinite=True)
            optimizer.step()
            if i%128==0:print(epoch,i,trainloss[-1],flush=True)
    val=evaluate()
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
def predict(label):
    items=[]
    for i in range(0,len(data['test']),6):
        group=data['test'][i:i+6]
        for r,q in zip(group,generate(tok,model,group)):
            items.append(dict(**package(r,q,label),errors=issues(q,r)))
    write(label+'.json',items)
    print(label,sum(not r['errors'] for r in items),'/',len(items),flush=True)
with model.disable_adapter():predict('before')
predict('after')
write('selection.json',dict(best_epoch=best_epoch))
shutil.make_archive('lecture_v4','zip',out)
