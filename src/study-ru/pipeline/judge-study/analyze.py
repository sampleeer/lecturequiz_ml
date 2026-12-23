"""Reapply the same decisions to both sets of scores, then join the external audit."""
import argparse,csv,json
from collections import Counter
from pathlib import Path
from experiment import ROOT, STAGES, frozen, getlog, validate, sha, pack, write
from validate import check
from safeguards import warnings
from evaluate import paired, kappa
from rules import build
from compare import dataset
from safeguards import screen

PARENT=ROOT.parent
MODELS=['qwen','gemma']

class Replay:
    def __init__(self,jobs,log):
        self.by_id={}
        for key,g in jobs.items():
            if log is not None:validate(log[key],g)
            for i,(_,job,y) in enumerate(g):
                self.by_id[job['stage'],job['id']]=(job,y if log is None else log[key]['values'][i])
        self.used=set()

    def run(self,stage,tasks,limit,letters):
        out={}
        for ident,t in tasks.items():
            key=(stage,ident)
            job,y=self.by_id[key]
            if job['prompt']!=t or job['letters']!=letters or limit!=job['limit']:
                raise ValueError(f'Запрос или порядок вариантов изменён: {key}')
            out[ident]=y
            self.used.add(key)
        return out

def load_notes():
    out={}
    for name,prefix in [('direct-audit.tsv','baseline/'),('pilot-audit.tsv','')]:
        with (PARENT/name).open() as f:
            for d in csv.DictReader(f,delimiter='\t'):
                k=prefix+d['id']
                stage,page=k.split('/')
                out[{'1':'initial','2':'recheck'}.get(stage,stage),page]=d
    return out

def original():
    data=json.loads((PARENT/'run/results.json').read_text())
    if sha(data)!='8c2279f6717449f0c1c8addd12f6338384382731b7da162a365902b2cb3a35ae':
        raise ValueError('Изменились исходные тексты или журнал')
    return data

def evaluate_log(log=None):
    data=original()
    tasks=frozen()
    if log is not None and set(log)!=set(tasks):raise ValueError('Нужны все 73 задания')
    replay=Replay(tasks,log)
    out={}
    for stage in STAGES:
        where={'baseline':lambda r:r['baseline'],'initial':lambda r:r['attempts'][0],
               'recheck':lambda r:r['attempts'][1]}[stage]
        originals={k:where(data[k]) for s,k in tasks if stage==s}
        rows=check(replay,{k:data[k]['slide'] for k in originals},
                   {k:o['proposal'] for k,o in originals.items()},
                   {k:o['route'] for k,o in originals.items()},stage)
        for k,r in rows.items():
            if log is None:assert r==originals[k],(stage,k)
            x=r['proposal']
            v=[x['answer'],*x['wrong']]
            values={name:r[name] for name in ('stable_key','four_ok','judge_ok','passed','answers','errors')}
            values['labels']=''.join(r['votes'][c] for c in v)
            values['screened']=r['passed'] and not warnings(x)
            values['agrees']=r['answers'][0]==r['answers'][1]
            out[stage,k]=values
    assert len(replay.used)==438
    return out

def rows(log):
    data=original()
    scores={'qwen':evaluate_log(),'gemma':evaluate_log(log)}
    notes=load_notes()
    assert set(scores['qwen'])==set(notes)
    records=[]
    for (stage,k),d in notes.items():
        row=data[k]
        r=row['baseline'] if stage=='baseline' else row['attempts'][int(stage=='recheck')]
        x=r['proposal']
        item={a:x[a] for a in ('q','answer','wrong','why')}
        records.append(dict(version=stage+'/'+k,page=k,stage=stage,route=r['route'],
            blind=sha([row['slide'],item])[:16],slide=row['slide'],item=item,warning=warnings(x),
            reference={v:bool(int(d[v])) for v in ('key','unique','ready')},note=d['reason'],
            **{m:scores[m][stage,k] for m in MODELS}))
    return records

def divide(a,b):return round(a/b,4) if b else None

def binary(pairs):
    tp=sum(a and b for a,b in pairs)
    fp=sum(a and not b for a,b in pairs)
    fn=sum(not a and b for a,b in pairs)
    tn=len(pairs)-tp-fp-fn
    return dict(n=len(pairs),pass_count=tp+fp,positive=tp+fn,tp=tp,fp=fp,fn=fn,tn=tn,
                precision=divide(tp,tp+fp),recall=divide(tp,tp+fn),f1=divide(2*tp,2*tp+fp+fn))

def report(rs,model):
    stats=Counter(letter for r in rs for letter in r[model]['labels'][1:])
    counts={c:sum(r[model][c] for r in rs) for c in ('agrees','stable_key','four_ok','judge_ok','passed','screened')}
    counts['key_true']=sum(r[model]['labels'][0]=='A' for r in rs)
    counts['distractors']=dict(stats)
    counts['n']=len(rs)
    counts['unique']=binary([(r[model]['judge_ok'],r['reference']['unique']) for r in rs])
    counts['ready']=binary([(r[model]['judge_ok'],r['reference']['ready']) for r in rs])
    return counts

def workflow(rs,m):
    """Fixed replay. Use existing repair only when this judge rejects the original."""
    chosen={}
    for r in sorted(rs,key=lambda r:r['stage']=='recheck'):
        if r['stage']=='baseline' or r['page'] in chosen:continue
        if r[m]['passed']:chosen[r['page']]=r
    return {k:[r['version'] for r in chosen.values() if test(r)]
            for k,test in {'before_guards':lambda r:True,'after_guards':lambda r:not r['warning'],
                           'text_after_guards':lambda r:r['route']=='text' and not r['warning'],
                           'ready_after_guards':lambda r:not r['warning'] and r['reference']['ready']}.items()}

def summary(rs):
    groups={'all':rs,'generated':[r for r in rs if r['route']!='rule'],
            'rules':[r for r in rs if r['route']=='rule'],
            'direct':[r for r in rs if r['stage']=='baseline'],
            'initial_text':[r for r in rs if r['stage']=='initial' and r['route']=='text'],
            'repair':[r for r in rs if r['stage']=='recheck']}
    stats={k:{m:report(v,m) for m in MODELS} for k,v in groups.items()}
    stats['workflow']={m:workflow(rs,m) for m in MODELS}
    return stats

def expert(rs,files):
    docs=[json.loads(Path(f).read_text()) for f in files]
    if len(docs)!=2 or len({d['reviewer'].strip() for d in docs if d['reviewer'].strip()})!=2:
        raise ValueError('Нужны два рецензента.')
    tasks,_=dataset(screen(original()))
    scores=[]
    for d in docs:
        if set(d['marks'])!=set(tasks):raise ValueError('Разметка должна охватывать 73 задания')
        marks={}
        for k,t in tasks.items():
            a=d['marks'][k]
            if (a['choice'] not in t['options']+['?'] or len(a['checks'])!=7 or
                not all(type(v) is bool for v in a['checks'])):raise ValueError('Формат оценки')
            marks[k]=a['choice']==t['item']['answer'] and all(a['checks'])
        scores.append(marks)
    return dict(agreement=kappa(*[[m[k] for k in tasks] for m in scores]),
        ready={m:binary([(r[m]['judge_ok'],all(t[r['blind']] for t in scores)) for r in rs]) for m in MODELS})

def save(rs,folder):
    info=summary(rs)
    write(folder/'summary.json',info)
    write(folder/'decisions.json',rs)
    with (folder/'comparison.tsv').open('w',newline='') as f:
        w=csv.writer(f,delimiter='\t')
        w.writerow(['version','route','ref_unique','ref_ready','q_labels','g_labels','q_stable','g_stable','q_ok','g_ok','question'])
        for r in rs:
            w.writerow([r['version'],r['route'],int(r['reference']['unique']),int(r['reference']['ready']),
                        *[r[m]['labels'] for m in MODELS],*[int(r[m]['stable_key']) for m in MODELS],
                        *[int(r[m]['judge_ok']) for m in MODELS],r['item']['q']])
    for key in ('all','generated','rules','direct','initial_text','repair'):
        print(key)
        for m,v in info[key].items():print(m,'N',v['n'],'stable',v['stable_key'],'ABBB',v['four_ok'],'strict',v['judge_ok'],
              'unique',v['unique']['tp'],'ready',v['ready']['tp'],'labels',v['distractors'])
    print(info['workflow'])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=ROOT/'results')
    p.add_argument('--review',nargs=2)
    a=p.parse_args()
    rs=rows(getlog(a.out/'gemma.jsonl'))
    save(rs,a.out)
    if a.review:write(a.out/'expert.json',expert(rs,a.review))
