"""Generate offline audit, quiz and blind double-review views from a pipeline run."""
from pathlib import Path
from random import Random
from collections import Counter
import csv,json,argparse
from inference import sha,pack,write
from evaluate import kappa,paired
from pipeline import stages
from safeguards import screen

def variants(results):
    groups=stages(results)
    for name,parent in [('checked','split'),('repaired','last'),('guarded','last')]:
        groups[name]={k:r if (results[k]['safe_candidate'] if name=='guarded' else r['passed']) else None
                      for k,r in groups[parent].items()}
    return groups

def dataset(results):
    tasks={}
    mapping={}
    for name,group in variants(results).items():
        mapping[name]={}
        for k,r in group.items():
            ident=None
            if r and r['status']=='ok':
                x={p:r['proposal'][p] for p in ['q','answer','wrong','why']}
                slide=results[k]['slide']
                ident=sha([slide,x])[:16]
                options=[x['answer'],*x['wrong']]
                Random(ident).shuffle(options)
                tasks[ident]=dict(item=x,slide=slide,blind=ident,options=options)
            mapping[name][k]=ident
    return tasks,mapping

def scores(results,mapping,marks):
    metrics={}
    for name,ids in mapping.items():
        valid={k:bool(i and marks[i]) for k,i in ids.items()}
        metrics[name]=dict(total=len(ids),available=sum(bool(i) for i in ids.values()),ready=sum(valid.values()),
                ready_text=sum(v for k,v in valid.items() if results[k]['route']=='text'))
        if name=='direct':base=valid
        else:metrics[name]['paired']=paired(base,valid)
    return metrics

def human(results,files):
    tasks,mapping=dataset(results)
    judges=[json.loads(Path(f).read_text()) for f in files]
    if len(judges)!=2 or len({j['reviewer'].strip() for j in judges if j['reviewer'].strip()})!=2:
        raise ValueError('Нужны два разных кода рецензента.')
    ratings=[]
    for j in judges:
        if set(j['marks'])!=set(tasks):raise ValueError('Неверный комплект ответов.')
        decisions={}
        for i,t in tasks.items():
            m=j['marks'][i]
            if (m['choice'] not in t['options']+['?'] or len(m['checks'])!=7 or
                not all(type(c) is bool for c in m['checks'])):raise ValueError('Некорректная оценка.')
            decisions[i]=m['choice']==t['item']['answer'] and all(m['checks'])
        ratings.append(decisions)
    consensus={i:all(j[i] for j in ratings) for i in tasks}
    return dict(study=scores(results,mapping,consensus),agreement=kappa(*[[m[i] for i in tasks] for m in ratings]),
        disagreement=[i for i in tasks if ratings[0][i]!=ratings[1][i]],
        accepted=[t for i,t in tasks.items() if consensus[i] and i in mapping['guarded'].values()],
        overrides=[t for i,t in tasks.items() if consensus[i] and i not in mapping['guarded'].values()
                   and (i in mapping['split'].values() or i in mapping['last'].values())])

def annotate(results):
    notes={}
    for prefix,f in [('A/','direct-audit.tsv'),('','pilot-audit.tsv')]:
        with open(f) as stream:
            for d in csv.DictReader(stream,delimiter='\t'):
                notes[prefix+d['id']]=d
    known={}
    for k,row in results.items():
        for label,r in zip(('A','1','2'),[row['baseline']]+row['attempts']):
            if r['status']!='ok':continue
            note=notes.pop(label+'/'+k)
            r['note']=note
            x={p:r['proposal'][p] for p in ['q','answer','wrong','why']}
            known[sha([row['slide'],x])[:16]]=note
    if notes:raise ValueError('Разметка относится к другой выборке.')
    tasks,mapping=dataset(results)
    return {col:scores(results,mapping,{i:known[i][col]=='1' for i in tasks}) for col in ['key','unique','ready']}

def page(dest,template,payload):
    dest.write_text(template.replace('/*DATA*/',pack(payload).replace('<','\\u003c')))

def build(folder,audit=False):
    raw=json.loads((folder/'results.json').read_text())
    if audit and sha(raw)!='8c2279f6717449f0c1c8addd12f6338384382731b7da162a365902b2cb3a35ae':
        raise ValueError('Журнал отличается от пилота. Снимите флаг --audit.')
    results=screen(raw)
    safe=[dict(slide=r['slide'],item=r['accepted']) for r in results.values() if r['safe_candidate']]
    write(folder/'screened.json',safe)
    tasks,mapping=dataset(results)
    order=list(tasks.values())
    Random(942).shuffle(order)
    template=Path('app.html.in').read_text()
    if order:page(folder/'review.html',template,dict(mode='review',rows=order))
    annotations=annotate(results) if audit else {}
    if audit:write(folder/'pilot-scores.json',annotations)
    payload=dict(mode='demo',quizzes=[safe],results=results,metrics=json.loads((folder/'summary.json').read_text()),audit=annotations)
    page(folder/'index.html',template.split('</script>')[0]+Path('dashboard.js').read_text()+'\n</script></html>',
         payload)
    print('Страниц',len(results),'Кандидатов',len(safe),'Уникальных заданий для рецензии',len(tasks))
    if audit:
        for name,t in annotations['ready'].items():
            print(name,t['available'],annotations['key'][name]['ready'],annotations['unique'][name]['ready'],t['ready'],t['ready_text'])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=Path('run'))
    p.add_argument('--audit',action='store_true',help='Подключить только разметку исходного пилота')
    p.add_argument('--review',nargs=2)
    a=p.parse_args()
    if a.review:
        result=human(screen(json.loads((a.out/'results.json').read_text())),a.review)
        write(a.out/'expert.json',result)
        print(json.dumps(result['study'],indent=2))
    else:build(a.out,a.audit)
