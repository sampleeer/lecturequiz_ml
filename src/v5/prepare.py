from sources import *
labels=load('../v4/demo/bank.json')
slides=dict(zip(labels['lectures'],load('../corpus.json')))
def context(lid,p):
    return slides[lid][p-1]
# Freeze page selection before inference, without any questions or labels for the open task.
pages={'n1':[15,20,24,26,30,37,40,48,53,57,60,68,69,80,90,95,101,104],
       'e1':[64,73,79,105,129,137], 'n3':[20,94,96,103,134,136]}
focus={'n1-30':'Основная идея','n1-48':'В ML привело','e1-64':'Увеличение обучающей','e1-73':'Семейство сетей','e1-79':'Семейство сетей','e1-105':'Таксономия','e1-129':'При решении','e1-137':'Mask R-CNN'}
open_rows=[]
for lid,ns in pages.items():
    for n in ns:
        rid=f'{lid}-{n}'
        page=context(lid,n)
        part=page[page.index(focus[rid]):] if rid in focus else page
        if rid=='n1-30':part=part.split('А потом')[0]
        if rid=='n1-48':part=part.split('Новая тема')[0]
        if rid=='n1-68':part=part.split('И теперь')[0]
        if rid=='n1-95':part=part.split(' • Обозначая')[0]+' • '+part.split(' • ')[-1]
        if rid=='n1-80':part=part.split('Это очень')[0][:33]+' • '+part[part.index('В целом'):]
        if rid=='n3-136':part=part[part.index('Llama 2'):]
        if rid=='n3-96':part=part[:part.index('слева')]
        if lid=='e1':part=re.split(' He K| et al| 1 3 | http| Одностадийные детекторы',part)[0]
        if rid=='n1-104':part=part[part.index('Основные выводы'):]
        if rid=='n1-20':part=part[part.index('Обычный подход'):].split(' • Нейронные')[0]
        if rid=='e1-129':part=part.split(' – –')[0]
        if rid=='e1-79':part=part.split(' 7 9')[0]
        if rid=='e1-105':part=part.split(' • На основе')[0]
        if rid=='n3-103':part=part[part.index('Маскированное внимание'):]
        if len(part)>480:part=part[:480].rsplit(' • ',1)[0]
        part=re.sub(r'(?: [0-9]){2,}$','',part)
        part=re.sub(r'\s+\d{1,3}$','',part.strip(' •;')).strip()
        assert all(x in page for x in part.split(' • '))
        open_rows.append(dict(id=rid,lecture=lid,topic='Focal Loss' if rid=='e1-129' else labels['lectures'][lid]['title'],page=n,quote=part))
keyed=load('../v4/holdout.json')
for k in 'n1-15 n1-20 n1-26 n1-60 n1-68 n1-100 e1-64 e1-73 e1-79 e1-87 e1-105 e1-118 e1-129 e1-137 n3-20 n3-94 n3-134'.split():
    r=next(r for r in labels['cards'] if r['id']==k)
    span=next((x['quote'] for x in open_rows if x['id']==k),r['quote'])
    if k=='n1-100':span=context('n1',100).split('𝑚')[0]
    keyed.append(dict(id=k,lecture=r['lecture'],topic=r['topic'],page=r['page'],quote=span,answer=r['answers'][0],wrong=r['answers'][1:]))
assert len(keyed)==len(open_rows)==30
dump('study.json',dict(fixed=keyed,open=open_rows))
for r in open_rows:print(r['id'],r['quote'][:55],'...',r['quote'][-55:])
