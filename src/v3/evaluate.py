import json,hashlib,random,re,html,collections
from pathlib import Path
from local import errors
def read(n):return json.loads(Path(n+'.json').read_text())
def dump(n,obj):Path(n+'.json').write_text(json.dumps(obj,ensure_ascii=False,indent=2))
def votes(q,c):
    k=hashlib.sha256(json.dumps([q,c['options']],ensure_ascii=False).encode()).hexdigest()
    return cache[k].count(c['correct'])
cache=read('votes')
idx={c['id']:c for c in read('cards') if c['split']=='test'}
decisions=read('decisions')
rows=[]
for label in ['base','selected']:
    for i,r in enumerate(read('run/'+label)):
        c=idx[r['id']]
        q=r['question']
        rows.append(dict(id=r['id'],label=label,source=r['source'],question=q,options=c['options'],key=c['correct'],page_id=r['page_id'],reason=decisions[label][i],format_ok=not errors(q,c),hits=votes(q,c),empty=votes('',c)))
dump('audit',rows)
stats=[]
for label in ['base','selected']:
    for method in ['none','hybrid','oracle']:
        group=[r for r in rows if r['label']==label and r['source']==method]
        stats.append([label,method,sum(r['format_ok'] for r in group),sum(r['hits']>=3 for r in group),sum(r['reason']=='OK' for r in group)])
print(stats)
for desc,rule in [('empty',lambda c:''),('ref',lambda c:c['question'])]:
    print(desc,sum(votes(rule(c),c)>=3 for c in idx.values()))
print('unique',len(set(r['question'] for r in rows)))
print('selected >=3',sum(r['hits']>=3 for r in rows),sum(r['hits']>=3 and r['reason']=='OK' for r in rows))
print('accepted',sum(r['reason']=='OK' for r in rows),len(set(r['question'] for r in rows if r['reason']=='OK')))
unique=list({(r['id'],r['question']):r for r in rows}.values())
random.Random(42).shuffle(unique)
blind=[]
key=[]
for j,r in enumerate(unique):
    c=idx[r['id']]
    ident='P'+str(101+j)
    blind.append(dict(id=ident,course='Ефимова · CV' if c['lecture']=='e5' else 'Николенко',lecture=c['lecture'][1],question=r['question'],options=c['options'],page=c['page']))
    key.append(dict(id=ident,correct=c['correct'],source_id=c['id'],question=r['question']))
dump('blind_key',key)
release=hashlib.sha256(json.dumps(blind).encode()).hexdigest()[:12]
template=Path('review-template.html').read_text()
Path('review.html').write_text(template.replace('32 задания по первым лекциям двух курсов','все задания по двум лекциям').replace('/ 32 ·','/ '+str(len(blind))+' ·').replace('лекция 1 ·','лекция \'+q.lecture+\' ·').replace('/*QUESTIONS*/',json.dumps(blind,ensure_ascii=False).replace('<','\\u003c')).replace('/*RELEASE*/',json.dumps(release)))
dump('review_id',release)
m=read('run/metrics')
search=read('full_search')['rows']
names={'none':'Без слайда','hybrid':'Поиск','oracle':'Заданный слайд','base':'Базовая','selected':'QLoRA'}
esc=html.escape
def table(title,heads,records):
    return '<h2>'+title+'</h2><table><tr>'+''.join('<th>'+h+'</th>' for h in heads)+'</tr>'+''.join('<tr>'+''.join('<td>'+esc(str(x))+'</td>' for x in record)+'</tr>' for record in records)+'</table>'
page="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>LectureQuiz · Результаты QLoRA</title>
<style>body{max-width:900px;margin:auto;padding:30px 5%;font:17px/1.55 system-ui;background:#f8f9f4;color:#16382f}h1{font-size:clamp(34px,5vw,56px);line-height:1.13;letter-spacing:-.04em}h2{margin-top:42px;line-height:1.2}td,th{padding:10px;text-align:left;border-bottom:1px solid #ccd9d1}table{width:100%;border-collapse:collapse;display:block;overflow:auto}td:first-child{width:34%}details{margin:8px 0;background:white;border-radius:10px;padding:14px}a,b{color:#00634f}summary{cursor:pointer}select{font:inherit;margin:5px;padding:8px}blockquote{padding-left:14px;border-left:3px solid #cd9550;margin-left:4px}small{color:#48635e}</style>
<small>ИТМО · Генерация тестовых заданий · Qwen2.5-7B-Instruct · Tesla T4</small>
<h1>После обучения ошибка снизилась. Что стало с вопросами?</h1>
<p>На десяти отложенных заданиях средняя ошибка предсказания токенов снизилась с <b>3,906 до 2,131</b> (−45,4%). При генерации с найденным контекстом обе модели дали по <b>2 пригодных вопроса из 10</b>. На этой выборке рост качества не доказан.</p>
<a href="demo/index.html">Открыть тренажёр</a> · <a href="review.html">Слепое рецензирование</a> · <a href="audit.json">Все оценки</a>
<h2>Как поставлен эксперимент</h2>
<p>Семь лекций дали 57 исходных заданий, включая 11 расчётных шаблонов. Числовые варианты увеличили набор до 90 формулировок. Для каждой подготовлены четыре инструкции — составить вопрос, решить его, объяснить ответ и исправить ошибочный ключ. Из 360 примеров только 90 непосредственно обучают генерации.</p>
<p>Валидация на лекциях n3 и e4. Тест на n4 и e5. По 10 заданий в каждой выборке. Все варианты одного задания остались вместе. Эти курсы использовались в предыдущих экспериментах, поэтому для обобщения на другие курсы нужна новая выборка.</p>
<p>QLoRA, 4 бита NF4, ранг 8, обучаются проекции Q и V. Обе эпохи по 45 шагов оптимизатора. Ошибка считается по токенам эталонного вопроса с маркером конца, затем усредняется по примерам. В режиме генерации эталон модели не передавался. Ей известны тема, ключ и четыре варианта.</p>"""
page+=table('Выбор контрольной точки',['Эпоха','Ошибка обучения','Валидация','Время, с'],[[x['epoch'],round(x['train'],3) if x['train'] else '—',round(x['validation'],3),round(x['seconds'])] for x in read('run/history')])
page+='<p>Выбрана эпоха 2 по минимуму ошибки валидации. Потери на обучении включают четыре задачи, валидация и тест измеряют только генерацию с заданным фрагментом.</p>'
page+=table('Сколько вопросов прошло каждую проверку',['Модель','Контекст','Формат','Решатель','Разбор'],[[names[a],names[b],c,d,e] for a,b,c,d,e in stats])
page+='''<p>В каждой строке 10 вопросов. Проверки независимы. Формат учитывает длину, язык, один вопросительный знак и прямые подсказки. Решатель Qwen 1.5B выбирает ключ хотя бы в трёх из четырёх циклических перестановок, не видя правильного ответа. Разбор — оценка ассистента по смыслу, соответствию лекции, однозначности и языку. Независимой экспертизы пока нет.</p>
<p>В 36 из 60 случаев решатель угадал ключ достаточно устойчиво. Из них только 9 прошли смысловую проверку. На исходных вопросах решатель прошёл 7 из 10, без вопросов — 2 из 10. Обе модели принадлежат одному семейству, поэтому их ошибки могут совпадать.</p>
<h2>Почему нужен контроль смысла</h2>
<blockquote>«Сколько параметров в модели Stable Diffusion?»</blockquote>
<p>Модель видела число 1,45 миллиарда. Правильный вариант в банке записан как 1 450. В вопросе пропущено «миллионов», и не указана версия. Такой вопрос нельзя выпускать, даже если проверяющая модель выбрала нужный вариант.</p>'''
records=[]
for method in ['word','char','e5','hybrid']:
    row=[dict(word='TF-IDF, слова',char='TF-IDF, тройки',e5='E5',hybrid='Сумма рангов')[method]]
    for kind in ['question','query']:
        for k in [1,3]:row.append(sum(r['kind']==kind and r['ranks'][method]<=k for r in search))
    records.append(row)
page+=table('Поиск по 1 171 странице',['Метод','Вопрос, топ-1','Топ-3','Тема и ключ, топ-1','Топ-3'],records)
page+='''<p>По 77 запросов, лекция известна. Засчитывается точная страница. Это локальная диагностика на всех разделах, включая обучающие. Полный вопрос недоступен до генерации. Для запроса по теме и ключу даже лучший метод редко находит нужную страницу с первой попытки.</p>
<p>В Colab поиск вёлся только среди отобранных фрагментов одной лекции. На 77 запросах E5 нашёл нужный фрагмент первым 46 раз, сумма рангов — 45. На 10 тестовых запросах гибридный поиск попал в цель 6 раз. Результаты по фрагментам нельзя переносить на полные PDF.</p>
<h2>Разбор 60 генераций</h2><p>Пять принятых выходов до обучения и шесть после содержат повторы. Всего 8 уникальных принятых формулировок, часть проверяет одно понятие. В демонстрацию вошли три вопроса по разным темам. Остальной банк составлен отдельно.</p>
<select id="model"><option value="">Обе модели</option><option value="base">Базовая</option><option value="selected">QLoRA</option></select>
<select id="result"><option value="">Все оценки</option><option value="yes">Приняты</option><option value="no">На доработку</option></select>'''
for r in rows:
    c=idx[r['id']]
    page+=f"""<details data-m="{r['label']}" data-r="{'yes' if r['reason']=='OK' else 'no'}"><summary>{r['id']} · {names[r['label']]} · {names[r['source']]} · {'Принят' if r['reason']=='OK' else 'Доработка'}</summary><blockquote>{esc(r['question'])}</blockquote><p>{esc(' / '.join(r['options']))}</p><p><b>Ключ</b> — {esc(r['options'][r['key']])}</p><p>Фрагмент для генерации — {r['page_id'] or 'нет'}. Эталон — {r['id']}. Попаданий решателя — {r['hits']}/4.</p><p>{esc(r['reason'])}</p></details>"""
page+="""<script>const m=document.querySelector('#model'),r=document.querySelector('#result');m.onchange=r.onchange=()=>document.querySelectorAll('details').forEach(el=>el.hidden=!!((m.value&&m.value!==el.dataset.m)||(r.value&&r.value!==el.dataset.r)))</script></html>"""
Path('report.html').write_text(page)
