"""Parse generated items, validate their structure, and rank using independent blind votes."""
from prompts import *
from sources import load as read,dump
from pathlib import Path
import math,zipfile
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
def cloud_data(data):
    with zipfile.ZipFile('lecture_v5.zip') as archive:
        assert archive.testzip() is None
        r=json.loads(archive.read('generation5.json'))
    assert r['revision']==read('models.json')['Qwen/Qwen3-8B']['revision']
    todo=tasks(data,[0,1])
    assert sha([r['revision'],todo])==r['fingerprint'] and set(r['raw'])=={k for k,_,_ in todo}
    return r['raw']
def build(data,source):
    if source=='q8':raw=cloud_data(data)
    else:
        f=read(source+'.json')
        raw=f['raw']
        if source=='q4':assert f['fingerprint']==sha(tasks(data,[2]))
    if source=='v4':
        return [item(r,k,raw[r['id']+'/'+k],True) for k in ['v4','prompt'] for r in data['fixed']]
    rows=[item(r,source,raw[r['id']+'/fixed'],True) for r in data['fixed']]
    return rows+[item(r,source+'-'+str(t),raw[r['id']+'/'+str(t)]) for t in ([2] if source=='q4' else [0,1]) for r in data['open']]
def solver_prompt(q,options,quote):
    return ('Реши тест. Выбери единственный верный вариант по материалу. Если верны несколько вариантов или ни один, выбери X. '
        'Напиши одну букву A, B, C, D или X.\nМатериал: '+quote+'\n'+q+'\n'+'\n'.join('ABCD'[j]+'. '+s for j,s in enumerate(options))+'\nX. Нет единственного ответа')
def grade(r,v):
    # The solver sees neither author, intended key, reasoning nor fact.
    if r['errors']:return dict(hits=0,passed=False,score=-1)
    assert v['fingerprint']==sha([r['q'],r['options'],r['quote']])
    hits=v['votes'].count(r['correct'])
    margin=sum(p[r['correct']]-max(x for j,x in enumerate(p) if j!=r['correct']) for p in v['p'])/4
    return dict(hits=hits,passed=hits>=3 and margin>0,score=round(hits+margin,6))
def best(rows):
    by={}
    for r in rows:
        if not r['passed']:continue
        if r['id'] not in by or r['score']>by[r['id']]['score']:by[r['id']]=r
    return list(by.values())
