"""Blind language-model checks plus a separate answer calculator for supported templates."""
from random import Random
import re
from author import lines
from evaluate import flags,norm,parse
from inference import pack,sha

def formula_check(s,x):
    """Recover the expected answer from the question, independently of generator seed."""
    q=x['q']
    ns=[int(v) for v in re.findall('[0-9]+',q)]
    if q.startswith('На вход ReLU'):
        expected=sum(max(0,v) for v in [-ns[0],ns[1]])
    elif 'Leaky ReLU' in q:
        expected=-ns[0]//10
    elif 'перцептрона веса' in q:
        expected=ns[0]*ns[2]-ns[1]*ns[3]
    elif 'Размер выборки' in q:
        expected=ns[0]
    elif 'в методе momentum' in q.lower():
        expected=ns[0]//2
    elif 'в остаточном блоке' in q.lower():
        expected=ns[0]+2
    elif 'MobileNet' in q:
        expected='1 × 1'
    elif 'детекторов' in q:
        t=s['quote'].split('Двустадийные',1)
        if len(t)!=2:return False
        def members(line):return {norm(v) for v in re.split(r'[–—-] ',line,maxsplit=1)[-1].split('•')[0].split(',')}
        a,b=members(t[0].split('Одностадийные')[-1]),members(t[1])
        return norm(x['answer']) in b-a and all(norm(w) in a-b for w in x['wrong'])
    elif 'после softmax' in q:
        expected=0
    elif 'KV-кэше' in q:
        layers,heads,width,tokens=ns
        expected=sum(2*width*heads*tokens for _ in range(layers))
    else:return False
    return norm(x['answer'])==norm(str(expected))

def verify_one(s,q,v):
    return f"""Проверь ответ студента по лекции. Ты видишь только один ответ.
A — верный ответ, прямо следует из материала и условия.
B — неверный ответ, противоречит материалу или условию.
C — недостаточно данных для вывода.
Не указанное в лекции само по себе не считается ложью. Выдай только букву A, B или C.
Материал: {s['quote']}
Вопрос: {q}
Ответ студента: {v}
Вердикт:"""

def solve(s,q,options):
    listing='\n'.join(f'{k}. {v}' for k,v in zip('ABCD',options))
    return f"""Реши тест по машинному обучению по фрагменту лекции. Верни одну букву A, B, C или D. Ответь E, если верны несколько вариантов или недостаточно данных.
Лекция: {s['quote']}
Вопрос: {q}
{listing}
Ответ:"""

def check(engine,slides,items,routes,stage):
    rows={}
    separate,choices={},{}
    for k,item in items.items():
        s=slides[k]
        x,reason=parse(pack(item))
        r=rows[k]=dict(proposal=item,status=reason,errors=[],flags=[],passed=False,route=routes[k])
        if not x:
            r['errors'].append('Нарушена схема задания ('+reason+'). Нужны три разных дистрактора и непустые поля.')
            continue
        r['flags']=list(flags(x,s))
        if routes[k]=='rule':
            r['passed']=formula_check(s,x)
            if not r['passed']:r['errors'].append('Ответ не совпал с независимым пересчётом.')
        else:
            if routes[k]=='text':
                i=x.get('line')
                evidence=lines(s)[i-1] if type(i)==int and 1<=i<=len(lines(s)) else ''
                r['evidence']=evidence
                if not evidence or not re.search(r'(?<!\w)'+re.escape(norm(x['answer']))+r'(?!\w)',norm(evidence)):
                    r['errors'].append('Ключ не найден дословно в выбранной строке. Исправь line или выбери точный ответ.')
            for flag in r['flags']:
                if flag in ('in_question','language','reference','aliases'):
                    r['errors'].append({'in_question':'Ключ дан в вопросе.','language':'Нужен русский вопрос.',
                        'reference':'Убери внешнюю отсылку.','aliases':'Обнаружены синонимы среди вариантов.'}[flag])
        options=[x['answer'],*x['wrong']]
        Random(sha([k,x['q'],42])).shuffle(options)
        r['order']=options
        for i,v in enumerate(options):separate[k+'/'+str(i)]=verify_one(s,x['q'],v)
        for i,seq in enumerate((options,options[::-1])):choices[k+'/'+str(i)]=solve(s,x['q'],seq)
    labels=engine.run(stage+'_option',separate,1,'ABC')
    solves=engine.run(stage+'_solve',choices,1,'ABCDE')
    for k,r in rows.items():
        if r['status']!='ok':continue
        x=r['proposal']
        options=r['order']
        answers=[]
        for i,seq in enumerate((options,options[::-1])):
            y=solves[k+'/'+str(i)]['label']
            answers.append(seq['ABCD'.index(y)] if y!='E' else None)
        verdicts={v:labels[k+'/'+str(i)]['label'] for i,v in enumerate(options)}
        r.update(votes=verdicts,answers=answers,stable_key=answers==[x['answer']]*2,
                 four_ok=verdicts[x['answer']]=='A' and all(verdicts[v]=='B' for v in x['wrong']))
        r['judge_ok']=r['stable_key'] and r['four_ok']
        if r['route']=='rule':continue  # judge is diagnostic when an exact answer is available
        if not r['stable_key']:r['errors'].append('Решатель не подтвердил ключ при двух порядках вариантов. Уточни условие.')
        if verdicts[x['answer']]!='A':r['errors'].append('Проверяющий не подтвердил верный ответ.')
        for v in x['wrong']:
            if verdicts[v]!='B':
                r['errors'].append('Заменить «'+v+'»: '+('тоже подходит.' if verdicts[v]=='A' else 'не опровергается.'))
        r['passed']=not r['errors']
    return rows
