import re,json,subprocess
from pathlib import Path
from collections import Counter
def split(s):
    s=re.sub(r'Название данного слайда|\bНазвание\b|\bданного слайда\b',' ',s)
    s=re.split(r'https?://|arXiv|\bProceedings|\bIEEE\b|\[1\] [A-Z]',s)[0]
    for t in re.split(r'[•●▪○]|(?<=[.!?;])\s+',s):
        t=re.sub(r'\s+',' ',t).strip(' ,;–:•')
        t=re.sub(r'(?: \d){2,}$','',t).strip()
        if not 54<=len(t)<=275 or len(re.findall('[а-яё]',t))<28:continue
        if re.search(r'[=<>@{}𝑎-𝟿]|(?:слайда|лекци|дедлайн|лабораторн|поставить балл|баллов|задание|много интересного|например:|поговорим|домашн|итмо|санкт-петербург|преподавател|обратите вниман|на этом курс|мы с вами|николенко|ефимов|практическ[а-я]* задан|©|\b2026\b)|\d \d \d|\?|^\d+\.',t,re.I):continue
        if t.count('(')!=t.count(')') or t.endswith('...'):continue
        yield t
def sources():
    keys=['n1','n2','n3','n4','e1','e2','e3','e4','e5','e6','e7']
    seen=set()
    for k,a in zip(keys,json.load(open('../corpus.json'))):
        for p,s in enumerate(a,1):
            if p==1:continue
            for t in split(s):
                norm=re.sub(r'[\W\d]+','',t.casefold())
                if norm[:48] in seen:continue
                seen.add(norm[:48])
                yield dict(lecture=k,page=p,quote=t)
if __name__=='__main__':
    a=list(sources())
    print(len(a),Counter(c['lecture'] for c in a))
    for c in a[::50]:print(c['quote'][:100])
