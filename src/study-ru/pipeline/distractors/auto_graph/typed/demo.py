"""Look up a saved key, or type the neighbors of an arbitrary new concept."""
import argparse
from named import *
def existing(i):
    x=dataset()[i]
    print(x['q'],'\nКлюч —',x['answer'])
    for e in read(OUT/'typed.json')[i].values():
        print(e['text'],'·',NAMES[e['relation']],'·',NAMES.get(e.get('name_code'),'нет метки'),'·',','.join(e['pages']))
    for m,ts in read(OUT/'results.json')[i].items():print(m,' | '.join(ts) or 'отказ')
def process(p):
    data=read(p.input/'pages.json')
    graph=read(p.input/('graph.json' if (p.input/'graph.json').exists() else 'rules.json'))
    deck=p.deck
    if deck not in data:raise ValueError('Не найдена лекция '+deck)
    peers=[h['text'] for h in lookup(graph,deck,p.answer)]
    ts=unique(peers+p.candidate)
    if not ts:raise ValueError('Нет кандидатов. Передайте дополнительные названия через --candidate.')
    refs=[j for j,s in enumerate(data[deck],1) if evidence(p.answer,s)]
    if not refs and not p.page:raise ValueError('Ключ не найден. Укажите номер страницы с помощью --page.')
    idx=p.page or refs[0]
    if not 1<=idx<=len(data[deck]):raise ValueError('Неверный номер страницы')
    snippet=data[deck][idx-1]
    ident=f'{deck}-{idx}'
    xs={ident:dict(answer=p.answer,q=p.question,quote=snippet)}
    pools={ident:dict(E1=p.candidate,E3=[],A2=peers)}
    jobs=batches(xs,pools)
    llm=Engine(p.out,p.author,p.judge,False)
    votes=infer(llm,jobs)
    edges,invalid=make_edges(xs,pools,data,graph,jobs,votes)
    accepted=[]; rejected=[]
    for j in range(0,len(ts),12):
        batch=ts[j:j+12]
        key=ident+'/'+str(j)
        raw=ask(llm,{key:group_prompt(xs[ident],batch)})[key]
        labels,extra=unpack(raw,batch)
        rejected.extend(extra)
        for t in batch:
            e=edges[ident][norm(t)]
            e['named']=labels[norm(t)]
            e['name_code']=e['rule'] or e['named']
            if e['name_code']=='A' and not any(link(t,b,data[deck]) for b in accepted):
                accepted.append(t)
    write(p.out/'report.json',dict(question=xs,edges=edges,invalid=invalid,unknown=rejected,
                                    suggestions=accepted[:3],incomplete=len(accepted)<3))
    print('Подсказки для преподавателя —',' | '.join(accepted[:3]) or 'нет')
    if len(accepted)<3:print('Не хватает подходящих вариантов.')
    print('Проверить смысл связей и однозначность ключа вручную.')
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--id',choices=list(dataset()))
    ap.add_argument('--input',type=Path,help='Каталог, созданный lecture.py')
    ap.add_argument('--deck',default='doc')
    ap.add_argument('--page',type=int)
    ap.add_argument('--answer');ap.add_argument('--question')
    ap.add_argument('--candidate',action='append',default=[])
    ap.add_argument('--out',type=Path)
    ap.add_argument('--author',type=Path,default=ROOT/'v5/weights')
    ap.add_argument('--judge',type=Path,default=ROOT/'model')
    opt=ap.parse_args()
    if opt.id:existing(opt.id)
    elif opt.input and opt.answer and opt.question and opt.out:
        if opt.out.resolve()==OUT.resolve():ap.error('Укажите отдельную папку вывода')
        process(opt)
    else:ap.error('Нужны --id или --input --question --answer --out')
