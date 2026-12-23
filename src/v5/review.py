"""Generate a model-masked questionnaire. Collect paired ratings, never conflate with the AI audit."""
from audit import *
def sheet(items):
    mapping={}
    tasks={'full':[],'fixed':[]}
    for r in sorted(items,key=lambda r:sha(['order-v5',r['uid']])):
        if not r['q']:continue
        code=sha(['blind-v5',r['uid']])[:12]
        mapping[code]=r
        tasks['full' if r['open'] else 'fixed'].append(dict(id=code,**{k:r[k] for k in ('q','options','correct','quote','why')}))
    return dict(tasks=tasks,version=sha(tasks)[:12]),mapping
def save_sheet(items,out):
    obj,_=sheet(items)
    (out/'review.html').write_text(Path('review-template.html').read_text().replace('/*REVIEW*/',json.dumps(obj,ensure_ascii=False).replace('<','\\u003c')))
if __name__=='__main__':
    data,lookup=sheet(rows())
    if len(sys.argv)!=3:raise SystemExit('python3 review.py reviewer1.json reviewer2.json')
    a,b=[read(f) for f in sys.argv[1:]]
    assert a['version']==b['version']==data['version']
    common={k for k in lookup if all(x['results'].get(k,{}).get('decision') for x in (a,b))}
    print('Оба эксперта оценили',len(common),'из',len(lookup))
    for label in sorted({r['model'] for r in lookup.values()}):
        ids=[k for k in common if lookup[k]['model']==label]
        pairs=[[x['results'][k] for x in (a,b)] for k in ids]
        accepted=sum(all(x['decision']=='Принять' and x['answer']==lookup[k]['correct'] for x in p) for k,p in zip(ids,pairs))
        print(label,'Оба приняли и выбрали ключ',accepted,'из',len(ids),'Совпадение решений',sum(x['decision']==y['decision'] for x,y in pairs))
