from sources import *
from graph import extract,match_tasks,taxonomy,checked
from numeric import variants
from render import render,encode
from collections import Counter
import html,subprocess,hashlib,random,re
from itertools import chain
FORMULAS=[
 ('Rectified linear unit','𝑥 < 0','relu','Активации'),
 ('LReLU','𝑎𝑥','leaky','Активации'),
 ('ПЕРЦЕПТРОН','Линейная комбинация','dot','Нейроны'),
 ('стохастический градиентный спуск','𝜂∇','sgd','Оптимизация'),
 ('momentum','сохраним часть скорости','moment','Оптимизация'),
 ('Llama 2 7B','4096','memory','Память'),
 ('вектор запроса','матрицу весов','query','Самовнимание'),
 ('MobileNet','3х3','channels','Свёртки')]
def formulas(slides):
    out={}
    for a,b,k,topic in FORMULAS:
        ids=[s['id'] for s in slides if a in s['quote'] and b in s['quote']]
        if len(ids)==1:out[ids[0]]=(k,topic)
    return out
def make(slides):
    graph=extract(slides);nums=formulas(slides)
    cards=[]
    for src in slides:
        uid=src['id']
        if uid in nums:
            kind,topic=nums[uid]
            opts=list(variants(kind))
            label='Формула и модель ошибки'
        elif (opts:=list(taxonomy(src))):
            kind='taxonomy';topic='Детекция';label='Категории из текста слайда'
        else:
            kind='graph';opts=list(match_tasks(graph,uid))
            if not opts:continue
            topic=next(e['group'] for e in graph if e['source']==uid)
            label='Сценарий и словарь понятий'
        assert all(map(checked,opts))
        cards.append(dict(**{k:src[k] for k in ('id','quote','lecture','page')},topic=topic,kind=kind,origin=label,variants=opts))
    return graph,cards
def flaws(q,answers):
    def norm(s):return ' '.join(s.casefold().replace('ё','е').strip(' .!?').split())
    if not q or len(answers)!=4:return ['Формат']
    normed=list(map(norm,answers))
    flags=[]
    if len(set(normed))!=4 or not all(normed):flags.append('Повтор')
    if any(re.fullmatch(r'да|нет|all of the above|все перечисленное|проверяемый факт',x) for x in normed):flags.append('Шаблонный вариант')
    if any(len(x)>3 and any(ch.isalpha() for ch in x) and re.search(r'(?<!\w)'+re.escape(x)+r'(?!\w)',norm(q)) for x in normed):flags.append('Повтор ответа в вопросе')
    if re.search(r'\b(\w{3,})\s+\1\b',norm(q)):flags.append('Повтор слова')
    if q.count('?')!=1 or not q.endswith('?'):flags.append('Форма вопроса')
    if any(re.search('в (тексте|материале)|на слайде',a,re.I) for a in [q,*answers]):flags.append('Ссылка на источник')
    return flags
def analyze(slides,cards):
    old=load('baseline.json')
    assert len(old)==120
    assert all(any(s['id']==r['id'] and s['quote']==r['quote'] for s in slides) for r in old)
    for r in old:r['flags']=flaws(r['q'],r['options'])
    # Human/AI tags enter only here, after the diagnostics.
    analysis={}
    for lid in ('n1','n3','e1','all'):
        items=[r for r in old if lid=='all' or r['lecture']==lid]
        issued=[r for r in items if r['winner']]
        new=[c for c in cards if lid=='all' or c['lecture']==lid]
        analysis[lid]=dict(pages=len(items)//4,baseline_issued=len(issued),baseline_accepted=sum(r['accepted'] for r in issued),
            any_accepted=len({r['id'] for r in items if r['accepted']}),generated=len(new),
            computed=sum(c['kind'] not in ('graph','taxonomy') for c in new),variants=sum(len(c['variants']) for c in new))
    analysis['flags']=dict(total=sum(bool(r['flags']) for r in old),bad=sum(bool(r['flags']) and not r['accepted'] for r in old),missed=sum(not r['flags'] and not r['accepted'] for r in old),good=sum(bool(r['flags']) and r['accepted'] for r in old))
    analysis['abstain']=[s['id'] for s in slides if not any(c['id']==s['id'] for c in cards)]
    return analysis,old
def sheet(rows,quiz,folder):
    rng=random.Random(610)
    group=[]
    for r in rows:
        if r['winner']:
            group.append(dict(uid='v5/'+r['id'],**{k:r[k] for k in ('q','options','correct','why','quote')}))
    for v in quiz:
        group.append(dict(uid='v6/'+v['id'],q=v['question'],**{k:v[k] for k in ('options','correct','why','quote')}))
    rng.shuffle(group)
    mapping={}
    for i,r in enumerate(group):
        key=r['options'][r['correct']]
        rng.shuffle(r['options']);r['correct']=r['options'].index(key)
        r['id']=str(i+1);mapping[r['id']]=r.pop('uid')
    data=dict(tasks={'full':group},version=hashlib.sha256(encode(group).encode()).hexdigest()[:12])
    dump(folder/'review-key.json',dict(version=data['version'],mapping=mapping))
    (folder/'review.html').write_text(Path('review-template.html').read_text().replace('<option value="fixed">Заданный ключ</option>','').replace('/*REVIEW*/',encode(data).replace('<','\\u003c')))
def report(stats,graph,cards,slides,folder):
    esc=html.escape
    htmlrows=''
    for k,name in [('n1','Николенко · 1'),('n3','Николенко · 3'),('e1','Ефимова · 1'),('all','Всего')]:
        x=stats[k]
        htmlrows+='<tr><th>'+name+'</th>'+''.join('<td>'+str(x[key])+'</td>' for key in ['pages','baseline_issued','baseline_accepted','generated','computed'])+'</tr>'
    body=''
    for src in slides:
        c=next((x for x in cards if x['id']==src['id']),None)
        label=src['id']
        title=c['topic']+' · '+str(len(c['variants']))+' вар.' if c else 'Пропуск'
        body+=f'<details><summary>{label}　{title}</summary><blockquote>{esc(src["quote"])}</blockquote>'
        if c:
            v=c['variants'][0]
            body+='<small>'+c['origin']+'</small><h3>'+esc(v['q'])+'</h3>'
            for i,(a,note) in enumerate(zip(v['answers'],v['feedback'])):
                body+=f'<p><b>{"✓ " if i==0 else ""}{esc(a)}</b>　{esc(note)}</p>'
        else:body+='<p>Нет подходящего правила или не хватает альтернатив в группе.</p>'
        body+='</details>'
    f=stats['flags'];total=stats['all']
    edges=''.join(f"<tr><th>{esc(e['head'])}</th><td>{esc(e['tail'])}</td><td>{e['source']}</td></tr>" for e in graph)
    page=f'''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>LectureQuiz · Опыт v6</title>
<style>body{{margin:0 auto;max-width:950px;padding:32px 18px 70px;background:#f6f7f2;color:#153a34;font:17px/1.5 system-ui}}a{{color:#09634f}}header{{display:flex;justify-content:space-between;flex-wrap:wrap}}h1{{line-height:1.05;font-size:clamp(34px,6vw,56px);letter-spacing:-.04em}}h2{{margin:32px 0 8px;line-height:1.2}}article,section{{padding:22px;border-radius:16px;background:white;overflow:auto}}article{{background:#113f36;color:#f6fff4;font-size:20px}}table{{border-collapse:collapse;width:100%;font-size:15px}}th,td{{padding:12px 9px;border-bottom:1px solid #d5e0dc;text-align:left}}details{{border-bottom:1px solid #ccd8cd;padding:13px 0}}summary{{cursor:pointer;font-weight:600}}blockquote{{margin:10px 0;padding:16px;background:#edf2e8;overflow-wrap:anywhere}}small{{color:#516654}}</style>
<header><b>LectureQuiz　/　06</b><a href="index.html">Пройти тест</a><a href="review.html">Слепое сравнение</a></header>
<h1>Из чего собран тест</h1>
<article>По {total['generated']} из 30 страниц построены задания. Для {total['computed']} страниц ответ вычисляется по формуле. Для остальных используются связи понятий и категории из лекции. Пригодность новых заданий ещё предстоит оценить.</article>
<h2>Сравнение на одинаковых страницах</h2>
<section><table><tr><th>Источник</th><th>Страниц</th><th>v5 выдано</th><th>v5 принято ИИ</th><th>v6 выдано</th><th>v6 расчётных</th></tr>{htmlrows}</table></section>
<p>v5 выбирала один вопрос из трёх по голосам решающей модели. В v6 формулы, формулировки сценариев, список ошибок и словарь подготовлены вручную. Программа сопоставляет текст с опорными фразами, подбирает альтернативы и меняет числовые параметры. Сравнение отражает покрытие. Оценивать прирост качества по этой таблице нельзя.</p>
<h2>Что ловят простые правила</h2>
<p>На 120 старых попытках фильтр формата, повторов и подсказок отметил {f['total']}. Среди них ИИ ранее отклонил {f['bad']}, принял {f['good']}. Остались незамеченными {f['missed']} отклонённых вопросов. Поэтому отсутствие формального дефекта само по себе не подтверждает корректность ответа.</p>
<h2>Примеры и пропуски</h2><p>Показана первая конфигурация каждой страницы. В тесте начальное число определяет выбор задач, параметров и порядок ответов. Разные конфигурации одной страницы могут отличаться только вариантами ответа.</p><section>{body}</section>
<h2>Связи понятий</h2><section><table><tr><th>Понятие</th><th>Характеристика</th><th>Страница</th></tr>{edges}</table></section>
<p>Характеристики — редакторские пояснения. Привязка по фразам не доказывает истинность каждого пояснения. У каждого вопроса есть выдержка для сверки.</p></html>'''
    (folder/'lab.html').write_text(page)
def publish(folder=Path('.')):
    slides=load('slides.json')
    graph,cards=make(slides)
    stats,old=analyze(slides,cards)
    flags=[(c['id'],v['q'],flaws(v['q'],v['answers'])) for c in cards for v in c['variants'] if flaws(v['q'],v['answers'])]
    assert not flags,flags[:3]
    b=render(cards,folder,'Выберите лекцию и номер варианта. Числа в задачах и варианты ответов меняются воспроизводимо.',[('lab.html','Как собран тест'),('review.html','Оценить задания')])
    dump(folder/'graph.json',graph);dump(folder/'metrics.json',stats)
    dump(folder/'diagnostics.json',[dict(uid=r['uid'],flags=r['flags']) for r in old])
    items=[]
    for lid in ('n1','n3','e1'):
        length=stats[lid]['generated']
        def run(n):return subprocess.check_output(['node','quiz.js',f"{lid}-{n}-42-"+b['version']],cwd=folder)
        items.extend(json.loads(run(length))['items'])
        (folder/f'{lid}-{min(10,length)}-42.json').write_bytes(run(min(10,length)))
    sheet(old,items,folder)
    report(stats,graph,cards,slides,folder)
    return b,stats
if __name__=='__main__':
    b,s=publish()
    print(b['version'],s)
    if Path('judgments.json').exists():
        from results import write
        write(Path('.'))
