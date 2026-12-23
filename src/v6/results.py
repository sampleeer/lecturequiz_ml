from judge import *
from collections import Counter
import html
def review_data():
    d=json.loads(Path('review.html').read_text().split('const source=',1)[1].split(', $=x=>',1)[0])
    key=load('review-key.json')
    assert key['version']==d['version']
    return d['version'],{r['id']:dict(**r,uid=key['mapping'][r['id']]) for r in d['tasks']['full']}
def verdicts():
    data=load('judgments.json')
    assert sig(batch())==data['signature']
    _,tasks=review_data()
    assert tasks.keys()==data['results'].keys()
    previous={r['id']:r['accepted'] for r in load('baseline.json') if r['winner']}
    records=[]
    for i,r in tasks.items():
        p=data['results'][i]
        assert len(p)==4 and all(len(v)==3 and abs(sum(v)-1)<1e-4 for v in p)
        labels=''.join('ABC'[v.index(max(v))] for v in p)
        key=r['correct']
        independent=labels[key]=='A' and labels.count('B')==3
        scores=[v[0] for v in p]
        rank_hit=scores.count(max(scores))==1 and scores[key]==max(scores)
        version,src=r['uid'].split('/')
        records.append(dict(version=version,source=src,id=i,q=r['q'],options=r['options'],key=key,
           decisions=labels,rank_hit=rank_hit,passed=independent,previous_ai=previous[src] if version=='v5' else None))
    return records
def write(folder):
    rr=verdicts();dump(folder/'verdicts.json',rr)
    blocks=[]
    for v in ('v5','v6'):
        sub=[r for r in rr if r['version']==v]
        c=Counter(''.join(r['decisions'] for r in sub))
        blocks.append(f"<li>{v} · Выдано {len(sub)}. Прошли строгую проверку {sum(r['passed'] for r in sub)}. По вариантам ответа A — {c['A']}, B — {c['B']}, C — {c['C']}.</li>")
    numeric={c['id'] for c in load(folder/'bank.json')['cards'] if c['kind'] not in ('graph','taxonomy')}
    for name,group in [('Теория v6',[r for r in rr if r['version']=='v6' and r['source'] not in numeric]),('Расчёты v6',[r for r in rr if r['version']=='v6' and r['source'] in numeric]),('Отклонённые редактором v5',[r for r in rr if r['previous_ai']==False])]:
        blocks.append(f"<li>{name} · Максимальная вероятность A у ключа в {sum(r['rank_hit'] for r in group)} из {len(group)} случаев.</li>")
    rows=''
    for r in sorted(rr,key=lambda x:(x['source'],x['version'])):
        options=''.join(f"<li>{s} · {html.escape(o)}{' ✓' if j==r['key'] else ''}</li>" for j,(s,o) in enumerate(zip(r['decisions'],r['options'])))
        rows+=f"<details><summary>{r['source']} · {r['version']} · {html.escape(r['q'])}</summary><ul>{options}</ul></details>"
    fragment='<h2>Проверка каждой альтернативы</h2><p>Локальная Qwen2.5 1.5B видела один ответ, вопрос и фрагмент без ключа. A — подтверждён, B — опровергнут, C — недостаточно данных. Пропускаем только один A на месте ключа и три B. В списке ключ отмечен галочкой.</p><ul>'+''.join(blocks)+'</ul><p>Это диагностика проверяющей модели. Она может ошибаться в вычислениях и не видеть сведений о других понятиях на соседних страницах. Эти решения не используются как оценка преподавателя.</p><section>'+rows+'</section>'
    path=folder/'lab.html'
    text=path.read_text()
    path.write_text(text.replace('<h2>Примеры и пропуски',fragment+'<h2>Примеры и пропуски'))
    print(*blocks)
def evaluate(a,b):
    version,tasks=review_data()
    assert a['version']==b['version']==version
    common={i for i in tasks if all(t['results'].get(i,{}).get('decision') for t in (a,b))}
    results={}
    for v in ('v5','v6'):
        results[v]={}
        for i in common:
            ver,k=tasks[i]['uid'].split('/')
            if ver!=v:continue
            results[v][k]=all(t['results'][i]['decision']=='Принять' and t['results'][i]['answer']==tasks[i]['correct'] for t in (a,b))
        print(v,'Оба выбрали ключ и приняли',sum(results[v].values()),'из совместно оценённых',len(results[v]))
    paired=results['v5'].keys() & results['v6'].keys()
    print('Парные страницы',len(paired),dict(Counter((results['v5'][k],results['v6'][k]) for k in paired)))
if __name__=='__main__':
    if len(sys.argv)==3:evaluate(load(sys.argv[1]),load(sys.argv[2]))
    else:print(Counter((r['version'],r['passed'],r['previous_ai']) for r in verdicts()))
