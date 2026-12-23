def contrast(r):
    return """Составь задание с единственным правильным ответом по одному факту из фрагмента университетской лекции.

1. Выбери факт с явно заданными условиями. Факт должен содержать проверяемую связь, формулу, назначение или числовое значение.
2. Спроси, что произойдёт при этом условии, чему равна величина или какое утверждение верно о конкретном методе. Назови конкретную модель и все условия в вопросе. Если есть неоднозначность, уточни контекст. Не спрашивай, какой метод обладает общим для многих свойством.
3. Правильный ответ следует из источника. Придумай три разные ошибки студента. В каждом неверном ответе измени одну существенную деталь верной связи так, чтобы источник прямо опровергал этот ответ. Все четыре варианта одинаковы по форме, краткие, взаимоисключающие. Не допускай синонимы, вложенные категории, повторы, варианты «да», «нет», «все», подсказки в вопросе.
4. Объясни ответ, повторив верную связь с её условиями. Не делай утверждений за пределами фрагмента. Не упоминай текст, слайд или источник. 
5. Пиши на естественном русском языке. Только JSON. Не более 12 слов в каждом поле, кроме вопроса (до 24 слов). Если точный вопрос составить нельзя, верни {}.
Пример формата для другого курса:
{"fact":"При увеличении радиуса вдвое площадь круга увеличится вчетверо.","q":"Как изменится площадь круга при удвоении радиуса?","answer":"Увеличится в 4 раза","wrong":["Увеличится в 2 раза","Увеличится в 8 раз","Уменьшится в 2 раза"],"why":"Площадь пропорциональна квадрату радиуса, а два в квадрате равно четырём."}

Раздел: """+r['topic']+'\nФрагмент: '+r['quote']
import gc
rev8='b968826d9c46dd6066d109eabc6255188de91218'
pilot=[(r['id']+'/3',contrast(r),300) for r in data['open']]
assert len(pilot)==30
p3=Path('contrast.json')
extra=json.loads(p3.read_text()) if p3.exists() else dict(revision=rev8,fingerprint=sha([rev8,pilot]),raw={})
assert extra['fingerprint']==sha([rev8,pilot])
if 'model' in globals():del model
gc.collect();torch.cuda.empty_cache()
if len(extra['raw'])<len(pilot):
    tok,model=load_on_gpu('Qwen/Qwen3-8B',rev8)
    for start in range(0,len(pilot),10):
        group=pilot[start:start+10]
        if all(x[0] in extra['raw'] for x in group):continue
        for (uid,_,_),s in zip(group,generate(group)):extra['raw'][uid]=s.strip()
        p3.write_text(json.dumps(extra,ensure_ascii=False))
        print('Contrast',len(extra['raw']),flush=True)
    del model
    gc.collect();torch.cuda.empty_cache()
allrows=[item(r,'q8-3',extra['raw'][r['id']+'/3']) for r in data['open']]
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

with zipfile.ZipFile('lecture_v5_contrast.zip','w',zipfile.ZIP_DEFLATED) as z:
    z.write(p3)
    z.writestr('votes.json',json.dumps(votes))
    z.writestr('meta.json',json.dumps(dict(solver=solver_name,revision=solver_rev,device=torch.cuda.get_device_name())))
from google.colab import files
files.download('lecture_v5_contrast.zip')
