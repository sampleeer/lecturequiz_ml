import json,hashlib,subprocess
from pathlib import Path
from validate import inputs,verify
from common import norm

def dump(o):return json.dumps(o,ensure_ascii=False,separators=(',',':'))
def inline(o):return dump(o).replace('<','\\u003c')

def build(data,run):
    demo=Path('demo')
    bank=json.loads(Path('base.json').read_text())
    bank.pop('version')
    records={r['id']:r for r in run['teacher']}
    for r in run['after']:records[r['id']]=r
    decisions=json.loads(Path('edited.json').read_text())
    for item in decisions:
        row=records[item['id']]
        original=row.get('teacher',row.get('question'))
        assert item['draft']==original,item['id']
        card={k:item[k] for k in ('q','why','answers','topic')}
        assert len(set(map(norm,card['answers'])))==4
        assert norm(card['answers'][0])==norm(row.get('answer') or row['options'][row['correct']])
        assert card['q'].endswith('?')
        card.update(id='v4-'+row['id'],origin=('Qwen 7B' if 'teacher' in row else 'Qwen 1.5B')+' · редактура v4',
                    lecture=row['lecture'],quote=row['quote'],page=row['page'])
        bank['cards'].append(card)
    assert len({c['id'] for c in bank['cards']})==len(bank['cards'])
    engine=(demo/'engine.js').read_text()
    bank['version']=hashlib.sha256((engine+dump(bank)).encode()).hexdigest()[:12]
    (demo/'bank.json').write_text(dump(bank))
    html=Path('view.html').read_text().replace('/*ENGINE*/',engine).replace('/*BANK*/',inline(bank))
    (demo/'index.html').write_text(html)
    for k,query in [('n1','Николенко'),('e1','Ефимова')]:
        (demo/(k+'-10-42.json')).write_bytes(subprocess.check_output(['node','demo/quiz.js',query,'лекция 1 10 вопросов вариант 42']))
    return bank

def blind(run):
    items=run['before']+run['after']
    key=[];questions=[]
    def hashed(r):
        return hashlib.sha256((r['origin']+'|'+r['id']).encode()).hexdigest()
    for r in sorted(items,key=hashed):
        entry=dict(id=hashed(r)[:10],question=r['question'],options=r['options'],
            page=r['page'],course='RL · лекция '+r['lecture'][1:])
        questions.append(entry)
        key.append(dict(**entry,source_id=r['origin']+'/'+r['id'],correct=r['correct']))
    version=hashlib.sha256(dump(questions).encode()).hexdigest()[:12]
    for name,obj in [('review_id',version),('blind_key',key)]:
        Path(name+'.json').write_text(dump(obj))
    html=Path('review-template.html').read_text().replace('/*QUESTIONS*/',inline(questions)).replace('/*RELEASE*/',inline(version))
    Path('review.html').write_text(html)
if __name__=='__main__':
    data=inputs();run=verify(data)
    blind(run)
    bank=build(data,run)
    print(bank['version'],len(bank['cards']))
