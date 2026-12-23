"""Recompute paired metrics from archived outputs and independent predictions."""
from collections import Counter
import json,re
from pathlib import Path
from validate import inputs,verify,digest
from common import norm,issues

def read(f):return json.loads(Path(f+'.json').read_text())
def clean(s):return re.sub(r'[^а-яa-z0-9]+',' ',norm(s)).strip()
def audit(data,run):
    from teacher_check import results
    info=results()
    for k in ('meta','train','valid','teacher'):assert info[k]==run[k]
    assert [r for r in read('verification') if r['origin']=='teacher']==read('teacher_check')
    hold=data['test']
    idx={r['id']:r for r in sum(data.values(),[])}
    notes=read('assessment')
    scores=read('verification')+read('control')+read('reference_check')
    qa={(r['origin'],r['id']):r for r in scores}
    assert len(qa)==len(scores)==len(run['train'])+len(run['valid'])+4*len(hold)
    assert len(notes)==2*len(hold)
    for result in scores:
        row=idx[result['id']]
        assert row['id'] in result['context'] and len(result['context'])==4
        assert all(idx[k]['lecture']==row['lecture'] for k in result['context'])
        assert result['span'] in '\n'.join(idx[k]['quote'] for k in result['context'])
        assert result['exact']==(clean(result['span'])==clean(row['answer']))
        assert (result['rank']==1)==(result['top']==row['id'])
    summary={}
    for part in ('train','valid','empty','reference','before','after'):
        rows=hold if part in ('empty','reference') else run[part]
        predictions=[qa[('teacher' if part in ('train','valid') else part,r['id'])] for r in rows]
        m=dict(n=len(rows),exact=sum(r['exact'] for r in predictions),
               top1=sum(r['rank']==1 for r in predictions),top3=sum(r['rank']<=3 for r in predictions))
        if part in ('before','after'):
            graded=[notes[part+'/'+r['id']] for r in rows]
            assert all(a['q']==r['question'] and isinstance(a['ok'],bool) and a['note'] for r,a in zip(rows,graded))
            m.update(form=sum(not r['errors'] for r in rows),leak=sum('leak' in r['errors'] for r in rows),
                     accepted=sum(a['ok'] for a in graded),
                     exact_and_accepted=sum(a['ok'] and s['exact'] for a,s in zip(graded,predictions)))
        summary[part]=m
    summary['pairs']=dict(Counter(('1' if notes['before/'+r['id']]['ok'] else '0')+('1' if notes['after/'+r['id']]['ok'] else '0') for r in hold))
    summary['train_flags']=dict(Counter(f for r in run['teacher'][:len(data['train'])] for f in issues(r['teacher'],r)))
    summary['history']=run['history']
    summary['epoch']=run['selection']['best_epoch']
    summary['input_sha256']=digest(data)
    for label in ('before','after'):
        sample=read('mlx-'+label)
        summary['mlx_'+label]=dict(n=len(sample['items']),form=sum(not r['errors'] for r in sample['items']))
    assert [r['id'] for r in read('mlx-before')['items']]==[r['id'] for r in read('mlx-after')['items']]
    return summary

if __name__=='__main__':
    data=inputs();summary=audit(data,verify(data))
    text=json.dumps(summary,ensure_ascii=False,indent=2)
    print(text)
    Path('metrics.json').write_text(text)
