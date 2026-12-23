"""One study with one retry. All stages can be reconstructed from inference logs."""
from pathlib import Path
import argparse,json
from inference import Engine,write,pack
from author import propose,route,repair
from generate import read_pdf,prompt
from evaluate import parse,paired
from validate import check

def run(slides,engine,baseline=None):
    data={s['id']:s for s in slides}
    if not data or len(data)!=len(slides):raise ValueError('Нужны уникальные ID страниц.')
    routes={}
    fixed={}
    for i,(k,s) in enumerate(data.items()):
        routes[k],item=route(s,42+i)
        if item:fixed[k]=item
    text={k:s for k,s in data.items() if routes[k]=='text'}
    proposals=propose(engine,text)
    initial={k:fixed.get(k,proposals.get(k,{})) for k in data}
    write(engine.root/'proposals.json',initial)
    if baseline:
        raw=[json.loads(line) for line in Path(baseline).read_text().splitlines()]
        if [v['slide'] for v in raw]!=slides or not all(v['arm']=='A' and v['prompt']==prompt(v['slide'],'A')
                and v['settings']['weights']['model.safetensors']==engine.info['author']['model.safetensors'] for v in raw):
            raise ValueError('Бейзлайн должен использовать те же страницы, запрос A и веса.')
        reference={r['slide']['id']:r['raw'] for r in raw}
    else:
        reference=engine.run('direct',{k:prompt(s,'A') for k,s in data.items() if routes[k]!='no_text'},300)
    candidates={k:parse(reference.get(k,'{}'))[0] or {} for k in data}
    first=check(engine,data,initial,routes,'initial')
    write(engine.root/'initial.json',first)
    rejected={k:r for k,r in first.items() if routes[k]=='text' and not r['passed']}
    changes=repair(engine,data,rejected)
    second=check(engine,data,changes,routes,'recheck')
    write(engine.root/'retry.json',second)
    base=check(engine,data,candidates,dict.fromkeys(data,'direct'),'baseline')
    for k,row in base.items():row['status']=parse(reference.get(k,'{}'))[1]
    result={}
    for k,s in data.items():
        tries=[first[k]]+([second[k]] if k in second else [])
        accepted=tries[-1]['passed']
        result[k]=dict(slide=s,route=routes[k],baseline=base[k],attempts=tries,
                       accepted=tries[-1]['proposal'] if accepted else None,
                       decision='candidate' if accepted else 'review' if routes[k]!='no_text' else 'no_text')
    write(engine.root/'results.json',result)
    write(engine.root/'candidates.json',[{'slide':r['slide'],'item':r['accepted']} for r in result.values() if r['accepted']])
    write(engine.root/'summary.json',summary(result))
    return result

def stages(result):
    return {'direct':{k:r['baseline'] for k,r in result.items()},
        'routing':{k:r['attempts'][0] if r['route']=='rule' else r['baseline'] for k,r in result.items()},
        'split':{k:r['attempts'][0] for k,r in result.items()},
        'last':{k:r['attempts'][-1] for k,r in result.items()}}

def summary(result):
    arms=stages(result)
    def stats(rows):
        return dict(n=len(rows),format=sum(r['status']=='ok' for r in rows),
                    **{a:sum(r.get(a,False) for r in rows) for a in ('stable_key','four_ok','judge_ok','passed')})
    out={s:stats(list(rows.values())) for s,rows in arms.items()}
    for s,rows in arms.items():
        out[s]['text_only']=stats([r for k,r in rows.items() if result[k]['route']=='text'])
    out['routes']={route:sum(r['route']==route for r in result.values()) for route in ['rule','text','no_text']}
    retry=[r['attempts'][1] for r in result.values() if len(r['attempts'])==2]
    out['retry']=stats(retry)
    out['paired_format']=paired(*[{k:v['status']=='ok' for k,v in arms[a].items()} for a in ('direct','split')])
    return out

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--input',type=Path,default=Path('slides.json'))
    parser.add_argument('--pdf')
    parser.add_argument('--pages',nargs='+',type=int)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--author',default='../../v5/weights')
    parser.add_argument('--judge',default='../../model')
    parser.add_argument('--baseline',type=Path)
    parser.add_argument('--replay',action='store_true')
    parser.add_argument('--audit',action='store_true',help='Только для зафиксированного пилота')
    a=parser.parse_args()
    if a.pdf:
        if not a.pages:parser.error('Для PDF укажите --pages')
        slides=[]
        for pg in a.pages:
            try:slides.extend(read_pdf(a.pdf,[pg]))
            except ValueError:slides.append(dict(id=f'pdf-{pg}',page=pg,topic=Path(a.pdf).stem,quote=''))
    else:slides=json.loads(a.input.read_text())
    engine=Engine(a.out,a.author,a.judge,a.replay)
    manifest=dict(slides=slides,baseline=a.baseline.read_text() if a.baseline else None)
    from inference import sha
    marker=engine.root/'input.sha256'
    if marker.exists() and marker.read_text().strip()!=sha(manifest):parser.error('Укажите новую папку --out для изменённых данных.')
    marker.write_text(sha(manifest)+'\n')
    result=run(slides,engine,a.baseline)
    from compare import build
    build(a.out,a.audit)
    print(json.dumps(summary(result),indent=2))
if __name__=='__main__':main()
