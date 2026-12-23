def normalize(s):
    return ' '.join(s.casefold().replace('ё','е').strip(' «».!?').split())
def parse(text):
    try:
        cleaned=re.sub(r'^\s*```(?:json)?\s*|\s*```\s*$','',text.strip(),flags=re.I)
        obj=json.loads(cleaned)
        if not isinstance(obj,dict):return {}
        if any(not isinstance(obj.get(k),str) for k in ('q','answer','fact','why')):return {}
        if not isinstance(obj.get('wrong'),list) or len(obj['wrong'])!=3 or not all(isinstance(s,str) for s in obj['wrong']):return {}
        return {k:[o.strip() for o in obj[k]] if k=='wrong' else obj[k].strip() for k in ('q','answer','fact','why','wrong')}
    except (ValueError,TypeError):return {}
def valid(q,options):
    flags=[]
    if not (18<=len(q)<=375 and q.count('?')==1 and q.endswith('?') and '\n' not in q):flags.append('формат')
    if len(re.findall('[а-яё]',q,re.I))<10 or re.search('[一-鿿]',q):flags.append('язык')
    if re.search(r'(?i)на (?:данном )?слайде|согласно (?:тексту|материалу|отрывку)|в (?:привед[ёе]нном |данном )?(?:тексте|фрагменте|отрывке)',q):flags.append('ссылка на текст')
    if len(set(map(normalize,options)))!=4 or any(not 1<=len(s)<=240 for s in options):flags.append('варианты')
    if any(len(s)>2 and re.search(r'(?<!\w)'+re.escape(normalize(s))+r'(?!\w)',normalize(q)) for s in options):flags.append('подсказка')
    if any(re.search('все (?:ответы|варианты)|нет верного|нет правильного|всё перечисленное',o,re.I) for o in options):flags.append('совокупный ответ')
    return flags
def item(r,label,raw,fixed=False):
    uid=r['id']+'/'+label
    if fixed:
        q=re.sub('^Вопрос: *','',raw.strip(),flags=re.I).strip('«»"')
        obj=dict(q=q,answer=r['answer'],wrong=r['wrong'],fact='',why='')
    else:obj=parse(raw)
    base={k:r[k] for k in ('id','quote','topic','lecture','page')}
    result=dict(**base,uid=uid,model=label)
    if not obj:return dict(**result,q='',options=[],correct=-1,errors=['структура JSON'],why='',fact='')
    opts=[obj['answer']]+obj['wrong']
    random.Random(r['id']+'42').shuffle(opts)
    errors=valid(obj['q'],opts)
    if not fixed and (len(obj['fact'])<9 or len(obj['why'])<14):errors.append('обоснование')
    return dict(**result,q=obj['q'],options=opts,correct=opts.index(obj['answer']),why=obj['why'],fact=obj['fact'],errors=errors)
def solver_prompt(q,options,quote):
    return ('Реши тест. Выбери единственный верный вариант по материалу. Если верны несколько вариантов или ни один, выбери X. '
        'Напиши одну букву A, B, C, D или X.\nМатериал: '+quote+'\n'+q+'\n'+'\n'.join('ABCD'[j]+'. '+s for j,s in enumerate(options))+'\nX. Нет единственного ответа')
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
