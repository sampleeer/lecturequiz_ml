"""E1 to E6, generative research protocol. Distinct from the deterministic course demo."""
import hashlib, json, random
from pathlib import Path
from judge import prompt
def decode(raw):
    try:
        x=json.loads(raw.strip().removeprefix('```json').removesuffix('```'))
        return x if isinstance(x,dict) else {}
    except (ValueError,TypeError):return {}
def valid_mc(x):
    return (all(isinstance(x.get(f),str) and x[f].strip() for f in ('q','answer','why')) and x['q'].strip().endswith('?')
      and isinstance(x.get('wrong'),list) and len(x['wrong'])==3 and all(isinstance(s,str) and s.strip() for s in x['wrong'])
      and len({s.lower().strip(' .') for s in [x['answer']]+x['wrong']})==4)
def trace(s):
    return hashlib.sha256(json.dumps(s,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def run_study(slides,generate,judge,folder,model_id):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    state=folder/'progress.json'
    cache=json.loads(state.read_text()) if state.exists() else {}
    def call(engine,jobs):
        ids=[trace([model_id,engine,j]) for j in jobs]
        missing={i:p for i,p in zip(ids,jobs) if i not in cache}
        for start in range(0,len(missing),8):
            keys=list(missing)[start:start+8]
            res=(generate if engine=='author' else judge)([missing[k] for k in keys])
            assert len(res)==len(keys)
            cache.update(zip(keys,res))
            tmp=state.with_suffix('.tmp')
            tmp.write_text(json.dumps(cache,ensure_ascii=False));tmp.replace(state)
            print(engine,len(cache),flush=True)
        return [cache[i] for i in ids]
    def pack(x):return json.dumps(x,ensure_ascii=False)
    sources=[r['topic']+'\n'+r['quote'] for r in slides]
    fact_prompt='Выдели один факт. Верни JSON {"fact":"утверждение с условиями","evidence":"дословная цитата"}. При нехватке данных верни {}.\n'
    facts=list(map(decode,call('author',[fact_prompt+s for s in sources])))
    graph_prompt='Извлеки проверяемые связи понятий. JSON {"edges":[["понятие","связь","объект","дословная цитата"]]} до 3 связей.\n'
    graphs=list(map(decode,call('author',[graph_prompt+s for s in sources])))
    def grounded(f,r):
        q=f.get('evidence')
        return isinstance(q,str) and len(q)>=6 and q in r['quote'] and isinstance(f.get('fact'),str) and f['fact'].strip()
    def edges(g,r):
        return [e for e in g['edges'] if isinstance(e,list) and len(e)==4 and all(isinstance(x,str) and x.strip() for x in e)
          and len(e[3])>=6 and e[3] in r['quote']] if isinstance(g.get('edges'),list) else []
    fs=[f if grounded(f,r) else {} for f,r in zip(facts,slides)]
    gs=[edges(g,r) for g,r in zip(graphs,slides)]
    instruction=('Составь один самодостаточный вопрос по-русски по лекции. Один ответ верен, остальные опровергаются фрагментом. '
       'Укажи все условия. Без подсказок. Только JSON {"q":"вопрос?","answer":"ответ","wrong":["A","B","C"],"why":"краткое объяснение"}. '
       'Если данных недостаточно, верни {}.\n')
    cases=[]
    for arm in (1,2,3,4):
        for i,s in enumerate(sources):
            if (arm==2 and not fs[i]) or (arm>=3 and not gs[i]):continue
            add='' if arm==1 else ('\nОпорный факт '+pack(fs[i]) if arm==2 else '\nСвязи '+pack(gs[i]))
            if arm==4:add+='\nКаждый неверный ответ должен соответствовать отдельной типичной ошибке студента. Убедись, что ошибка противоречит условию.'
            cases.append((arm,i,instruction+s+add))
    logs={f'E{a}':[{} for _ in slides] for a in range(1,7)}
    for (a,i,p),raw in zip(cases,call('author',[p for _,_,p in cases])):
        x=decode(raw)
        logs['E'+str(a)][i]=dict(raw=raw,item=x if valid_mc(x) else {})
    def assess(items):
        jobs=[];indexes=[]
        for i,x in enumerate(items):
            if not x:continue
            for opt in [x['answer']]+x['wrong']:
                jobs.append(prompt(x['q'],opt,slides[i]['quote']));indexes.append(i)
        labels=[[] for _ in items]
        for i,decision in zip(indexes,call('judge',jobs)):labels[i].append(decision)
        return [dict(item=x,labels=l,passed=l==list('ABBB')) for x,l in zip(items,labels)]
    originals=[r.get('item',{}) for r in logs['E4']]
    logs['E5']=assess(originals)
    repair=[(i,instruction+sources[i]+'\nИсправь задание с учётом оценок A верно, B неверно, C недостаточно данных в порядке ключ, затем альтернативы. '+pack(r))
      for i,r in enumerate(logs['E5']) if not r['passed'] and r['item']]
    repaired=originals[:]
    for (i,p),raw in zip(repair,call('author',[p for _,p in repair])):
        x=decode(raw);repaired[i]=x if valid_mc(x) else {}
    logs['E6']=assess(repaired)
    result=dict(model=model_id,slides=slides,facts=fs,edges=gs,stages=logs)
    (folder/'experiment.json').write_text(pack(result))
    for k,v in logs.items():print(k,sum(bool(x.get('passed',x.get('item'))) for x in v),'/',len(slides))
    return result
