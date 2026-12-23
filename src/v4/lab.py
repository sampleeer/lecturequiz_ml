from pathlib import Path
import json
from common import package,issues
from publish import inline
from validate import inputs,verify

def create_lab(data,run):
    bank=json.loads(Path('demo/bank.json').read_text())
    labels={k:f"{l['course']} · {l['number']}" for k,l in bank['lectures'].items()}
    labels.update(r7='RL · 7',r8='RL · 8')
    results=json.loads(Path('verification.json').read_text())
    qa={(r['id'],r['origin']):r for r in results}
    selected={r['id']:r for r in json.loads(Path('edited.json').read_text())}
    notes=json.loads(Path('assessment.json').read_text())
    flags=dict(format='формат',language='язык',leak='вариант в вопросе',meta='ссылка на текст',number='лишнее число',duplicate='повтор')
    def draft(r):
        name={'mlx-base':'Mac · базовая Qwen 1.5B','mlx-v4':'Mac · Qwen 1.5B с адаптером','teacher':'Qwen 7B','before':'Qwen 1.5B до обучения','after':'Qwen 1.5B с выбранным адаптером'}[r['origin']]
        key=r['origin']+'/'+r['id']
        note=''
        if r['origin'] in ('before','after'):
            review=notes[key]
            assert review['q']==r['question']
            note=('Принято. ' if review['ok'] else 'Нужна правка. ')+review['note']
        return dict(q=r['question'],name=name,errors=[flags[k] for k in r['errors']],qa=qa.get((r['id'],r['origin'])),note=note)
    def row(group,*drafts):
        r=drafts[0]
        return dict(group=group,drafts=list(map(draft,drafts)),final=None if group=='mlx' else selected.get(r['id']),
                    **{k:r[k] for k in ('id','quote','lecture','page','options','correct')})
    rows=[row('test',a,b) for a,b in zip(run['before'],run['after'])]
    accepted={r['id'] for s in ['train','valid'] for r in run[s]}
    for i,r in enumerate(run['teacher']):
        q=r['teacher']
        err=issues(q,r)
        if not err and r['id'] not in accepted:err=['duplicate']
        rows.append(row('train' if i<len(data['train']) else 'valid',dict(**package(r,q,'teacher'),errors=err)))
    local=[json.loads(Path('mlx-'+label+'.json').read_text()) for label in ('before','after')]
    assert local[0]['request']==local[1]['request']
    for a,b in zip(local[0]['items'],local[1]['items']):
        assert [a[k] for k in ('id','quote','options','correct')]==[b[k] for k in ('id','quote','options','correct')]
        rows.append(row('mlx',a,b))
    metrics=[[ str(len(run['train']))+' / '+str(len(data['train'])),'оставлено для обучения']]
    for name,title in [('before','до обучения'),('after','после обучения')]:
        ids=run[name]
        count=sum(notes[name+'/'+r['id']]['ok'] for r in ids)
        metrics.append([str(count)+' / '+str(len(ids)),'пригодно по оценке ИИ '+title])
    metrics.append([str(len(selected)),'черновиков отредактировано для тренажёра'])
    template=Path('lab-template.html').read_text()
    Path('lab.html').write_text(template.replace('/*DATA*/',inline(dict(labels=labels,rows=rows,metrics=metrics))))
if __name__=='__main__':
    data=inputs();create_lab(data,verify(data))
