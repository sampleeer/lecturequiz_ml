import os,json,re,random,math,sys
from pathlib import Path
from collections import Counter,defaultdict
from functools import lru_cache
import pymorphy3
from sources import sources
os.chdir(Path(__file__).resolve().parent)
m=pymorphy3.MorphAnalyzer()
stop=set('пример задача основа работа число проблема способ результат использование выход вход значение время качество случай шаг раз часть вариант метод подход статья команда уровень размер вид набор вещь точка элемент количество информация способ конец начало год человек вопрос номер отличие идея выбор обучение данные модель сеть изображение функция параметр признак процесс название область множество возможность зависимость'.split())
@lru_cache(None)
def tag(w):
    if re.fullmatch('[a-zA-Z][a-zA-Z0-9-]+',w):
        if not any(x.isupper() for x in w) or len(w)<3 or w.lower() in 'the for one all from with can also main original ben year university arxiv and how use model image'.split():return
        return ('en',w.lower())
    if not re.fullmatch('[а-яёА-ЯЁ]{5,}',w):return
    p=m.parse(w)[0]
    if p.tag.POS!='NOUN' or p.normal_form in stop or any(x in p.tag for x in ('Name','Surn','Patr','Geox','Orgn')):return
    return (str(p.tag.case)+'-'+str(p.tag.number),p.normal_form)
def words(s):return re.findall(r'(?<![\w-])[A-Za-zА-Яа-яЁё][\w-]+(?![\w-])',s)
def main():
    allrows=list(sources())
    lex=defaultdict(dict);freq=Counter()
    for c in allrows:
        for w in words(c['quote']):
            if tag(w):
                code,k=tag(w);freq[k]+=1
                if c['lecture']!='e6':lex[code][k]=w if code=='en' else w.lower()
    rows=[]
    for c in allrows:
        q=c['quote']
        if re.search(r'[a-z]\.(?:[ ,]|$)|\d \d |^[а-яё]+ (?:мы |я )|\b(?:это всё|сегодня|дальше|здесь|почему|можно ещё|как мы|мы уже|было бы|теперь мы|на прошлом|в нашем|на рисунке|у нас|итак|смотрите|давайте|на слайде|вот|курс|впрочем|стоит ли)\b|\b[A-ZА-Я]{7,}\b|\d{2,}$|[\[\]<>@]|[\u200b-\u200f]|[一-龥]',q):continue
        found=[]
        for w in words(q):
            if not tag(w) or q.lower().count(w.lower())!=1:continue
            group,k=tag(w)
            pool=lex[group]
            if len(pool)<6:continue
            score=(5 if group=='en' else 0)+min(4,math.log2(freq[k]+1))+min(3,len(w)/4)
            found.append((score,w,k,group))
        if not found:continue
        score,key,k,group=max(found)
        pool=[v for u,v in lex[group].items() if u!=k and v.casefold() not in q.casefold()]
        if len(pool)<5:continue
        score+=2*(q[0].isupper())+int(len(q)>80)-2*int(q.startswith(('Но ','Если ','Так ','При этом','Для этого','После этого','Ещё ')))
        rows.append(dict(**c,answer=key,group=group,score=round(score,3),lemma=k))
    seen=Counter();seenkey=Counter();keep=[]
    for row in sorted(rows,key=lambda c:-c['score']):
        pt=row['lecture'],row['page']
        if seen[pt]>=2 or seenkey[row['lemma']]>=6:continue
        if row['lecture']=='e6' and sum(x['lecture']=='e6' for x in keep)>=20:continue
        if any(set(row['quote'].lower().split()).intersection(x['quote'].lower().split()).__len__()/max(len(x['quote'].split()),len(row['quote'].split()))>.78 for x in keep):continue
        seen[pt]+=1;seenkey[row['lemma']]+=1
        keep.append(dict(id=f"{pt[0]}-{pt[1]}-{seen[pt]}",**row))
    print(len(rows),len(keep),Counter(x['lecture'] for x in keep))
    Path('pool.json').write_text(json.dumps(keep,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
