# Continue the same session using only the already supplied extracts.
import gc
base8=json.loads(Path('generation5.json').read_text())
assert base8['fingerprint']==sha(['b968826d9c46dd6066d109eabc6255188de91218',tasks(data,[0,1])])
assert set(base8['raw'])=={key for key,_,_ in tasks(data,[0,1])}
q4rev='cdbee75f17c01a7cc42f958dc650907174af0554'
q4todo=tasks(data,[2])
p4=Path('q4.json')
q4=json.loads(p4.read_text()) if p4.exists() else dict(model='Qwen/Qwen3-4B-Instruct-2507',revision=q4rev,fingerprint=sha(q4todo),raw={})
assert q4['fingerprint']==sha(q4todo)
if 'model' in globals():del model
gc.collect();torch.cuda.empty_cache()
def load_on_gpu(name,rev):
    t=AutoTokenizer.from_pretrained(name,revision=rev,padding_side='left')
    m=AutoModelForCausalLM.from_pretrained(name,revision=rev,quantization_config=bits,device_map={'':0},dtype=torch.float16,attn_implementation='sdpa').eval()
    return t,m
if len(q4['raw'])<len(q4todo):
    tok,model=load_on_gpu(q4['model'],q4rev)
    for start in range(0,len(q4todo),10):
        group=q4todo[start:start+10]
        if all(x[0] in q4['raw'] for x in group):continue
        for (uid,_,_),s in zip(group,generate(group)):q4['raw'][uid]=s.strip()
        p4.write_text(json.dumps(q4,ensure_ascii=False))
        print('4B',len(q4['raw']),flush=True)
    del model
    gc.collect();torch.cuda.empty_cache()
allrows=[]
for r in data['fixed']:
    for lab,pack in [('q4',q4),('q8',base8)]:allrows.append(item(r,lab,pack['raw'][r['id']+'/fixed'],True))
for r in data['open']:
    for lab,pack,turn in [('q4',q4,2),('q8',base8,0),('q8',base8,1)]:
        allrows.append(item(r,lab+'-'+str(turn),pack['raw'][r['id']+'/'+str(turn)]))
solver_name='Qwen/Qwen2.5-1.5B-Instruct'
solver_rev='989aa7980e4cf806f80c7fef2b1adb7bc71aa306'
tok,model=load_on_gpu(solver_name,solver_rev)
ids=[tok.encode(x,add_special_tokens=False) for x in 'ABCDX']
assert all(len(x)==1 for x in ids)
todo5=[];votes={}
for r in allrows:
    if r['errors']:continue
    uid=r['uid']
    votes[uid]=dict(fingerprint=sha([r['q'],r['options'],r['quote']]),votes=[],p=[])
    for k in range(4):
        order=[(k+i)%4 for i in range(4)]+[4]
        question=solver_prompt(r['q'],[r['options'][i] for i in order[:4]],r['quote'])
        message=tok.apply_chat_template([dict(role='user',content=question)],tokenize=False,add_generation_prompt=True)
        todo5.append((uid,order,message))
with torch.inference_mode():
    for start in range(0,len(todo5),12):
        batch=todo5[start:start+12]
        x=tok([x[2] for x in batch],return_tensors='pt',padding=True,add_special_tokens=False).to('cuda')
        scores=model(**x,use_cache=False,logits_to_keep=1).logits[:,-1,[i[0] for i in ids]].float().softmax(-1).cpu().tolist()
        for (uid,order,_),prob in zip(batch,scores):
            votes[uid]['p'].append([round(prob[order.index(j)],6) for j in range(5)])
            votes[uid]['votes'].append(order[prob.index(max(prob))])
        if start%120==0:print('Check',start,len(todo5),flush=True)
with zipfile.ZipFile('lecture_v5_compare.zip','w',zipfile.ZIP_DEFLATED) as z:
    z.write(p4);z.write('generation5.json')
    z.writestr('votes.json',json.dumps(votes))
    z.writestr('meta.json',json.dumps(dict(solver=solver_name,revision=solver_rev,device=torch.cuda.get_device_name())))
    z.writestr('pip.txt',subprocess.check_output([sys.executable,'-m','pip','list','--format=freeze']))
from google.colab import files
files.download('lecture_v5_compare.zip')
