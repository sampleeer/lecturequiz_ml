from pathlib import Path
import json,subprocess,random,hashlib
from lexical import Search
def dump(f,a):Path(f).write_text(json.dumps(a,ensure_ascii=False,indent=2))
def task(r,ctx):
    key=r['options'][r['correct']]
    return ('Составь один однозначный вопрос по-русски для университетского теста. Выведи только вопрос. '
            'Все варианты должны отвечать на вопрос грамматически, но верен лишь ключ. Не пиши варианты, ключ или пояснение. '
            'Если ключ — число, включи в условие данные для его вычисления.\nРаздел: '+r['topic']+'\nКлюч: '+key+
            '\nВарианты: '+' / '.join(r['options'])+'\nМатериал: '+ctx)
def prepare():
    rows=json.loads(subprocess.check_output(['node','samples.js']))
    unique={r['id']:r for r in reversed(rows)}
    cards=[unique[k] for k in sorted(unique)]
    for r in cards:r['query']=r['topic']+' '+r['options'][r['correct']]
    for r in cards:
        local=[c for c in cards if c['lecture']==r['lecture']]
        for mode in ('word','char'):
            order=Search([c['quote'] for c in local],mode).rank(r['query'])
            r[mode]=[local[i]['id'] for i in order]
    tasks=[]
    for r in rows:
        key=r['options'][r['correct']]
        q=r['question']
        ctx=r['quote']
        options=' / '.join(r['options'])
        wrong=r['options'][(r['correct']+1)%4]
        pairs=[
          ('generate',task(r,ctx),q),
          ('answer','Выбери единственный верный ответ. Верни его текст без пояснений.\n'+q+'\n'+options,key),
          ('explain','Объясни правильный ответ в одном-двух предложениях.\n'+q+'\nОтвет: '+key,r['why']),
          ('repair','Исправь ошибочный ключ. Напиши только правильный вариант.\n'+q+'\nВарианты: '+options+'\nПредложенный ключ: '+wrong,key)]
        if r['split']!='train':pairs=pairs[:1]
        for kind,p,y in pairs:
            tasks.append([r['id'],r['split'],kind,p,y])
    assert len(set(t[3] for t in tasks))==len(tasks)
    assert all(len({r['split'] for r in rows if r['lecture']==l})==1 for l in set(r['lecture'] for r in rows))
    for split in ['train','valid','test']:
        print(split,len([t for t in tasks if t[1]==split]),len([r for r in rows if r['split']==split]),len([r for r in cards if r['split']==split]))
    dump('tasks.json',tasks);dump('cards.json',cards)
if __name__=='__main__':prepare()
