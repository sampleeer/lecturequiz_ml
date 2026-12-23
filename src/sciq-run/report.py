from graph import *
import fix
notes="""Текст сообщает о проводимости воды с примесями, но не объясняет механизм через ионы. Альтернативы повторяют друг друга.
В разборе перепутаны метеор и космическое тело, добавлены неподтверждённые детали.
Ошибка перевода термина «железодефицитная».
Опечатка в вопросе и неестественная формулировка про создание семьи.
Vertebrates переведено как «вертикальные животные» вместо «позвоночные».
Вопрос спрашивает о причинах, ключ повторяет наблюдение. Смешаны английская и русская терминология.
Две задачи в одном вопросе. Только ключ отвечает на обе, что выдаёт его по форме.
Основной ключ верен, но пояснение о значении слова «метеор» противоречит исходной фразе.
Вместо альтернатив стоят A, B и C.
Неупоминание других продуктов в источнике ошибочно принято за отсутствие в них кальция.
Альтернативы содержат категоричные утверждения и проверяют другие свойства клеток, а не уровни организации.
+
Вопрос не привязан к конкретной рекомендации из фрагмента. Отсутствие других напитков в нём не доказывает, что они не подходят.
Некорректная терминология, один из вариантов неправдоподобен.
Срединно-океанический хребет ошибочно переведён как морской риф.
Вместо альтернатив стоят A, B и C.
Объяснение про полное отсутствие ионов не следует из текста.
+
В варианте остались иероглифы, а jawless переведено неверно.
Смешаны излучение и конвекция, в условии нет описания движения воздуха для единственного ответа.
+""".splitlines()
assert len(notes)==len(blind())
ratings={(k,i):note for (k,i,x),note in zip(blind(),notes)}
assert all((ratings[(k,i)].startswith('Вместо альтернатив'))== (not fix.valid_mc(x)) for k,i,x in blind())
g=list(graphs())
assert sum(bool(r['confirmed']) for r in g)==2
with tempfile.TemporaryDirectory() as d:
    Path(d,'progress.json').write_bytes(z.read('progress.json'))
    assert old.run_study(s,None,None,d,a['model'])==a
def test(n,i,mode):
    x=st[n][i].get('item',{})
    if mode=='parsed':return bool(x)
    if mode=='valid':return fix.valid_mc(x)
    return ratings.get((n,i))=='+'
metrics={}
for mode in ('parsed','valid','editor'):
    v=[[test(n,i,mode) for i in range(len(s))] for n in ('E1','E2','E4')]
    metrics[mode]=dict(E1_E2=paired(v[0],v[1]),E1_E4=paired(v[0],v[2])) if mode!='editor' else dict(E1_E2=paired(v[0],v[1]))
    print(mode,metrics[mode])
save('metrics.json',metrics)
save('review-ai.json',[dict(method=k,id=s[i]['id'],decision=note) for (k,i),note in ratings.items()])
esc=html.escape
def section(i):
    r=s[i]
    out=f'<details><summary>{esc(r["id"])}　·　{esc(r["quote"][:64])}…</summary><blockquote>{esc(r["quote"])}</blockquote>'
    for k in ('E1','E2','E3','E4'):
        rec=st[k][i];x=rec.get('item')
        out+='<h3>'+k+'</h3>'
        if not x:
            desc='Нет входного факта или связи' if not rec else 'Пустой ответ {}' if rec['raw'].strip()=='{}' else 'Нарушение формата'
            out+=f'<p>{desc}</p>'
            if rec and desc=='Нарушение формата':out+='<details><summary>Посмотреть ответ</summary><pre>'+esc(rec['raw'])+'</pre></details>'
            continue
        out+='<b>'+esc(x['q'])+'</b><p>Ключ — '+esc(x['answer'])+'</p><p>Альтернативы — '+esc(' / '.join(x['wrong']))+'</p><p>'+esc(x['why'])+'</p>'
        note=ratings.get((k,i))
        if note:out+='<aside>'+('Принято ИИ без изменений' if note=='+' else esc(note))+'</aside>'
    if st['E5'][i]['labels']:out+='<p>Судья E5 и E6 выдал A, A, B, B. Ключ и первый отвлекающий ответ признаны верными. После попытки исправления текст остался прежним.</p>'
    return out+'</details>'
assert st['E5']==st['E6']
table=''
for k in ('E1','E2','E3','E4'):
    group=st[k]
    vals=[sum(map(bool,group)),sum(bool(r.get('item')) for r in group),sum(fix.valid_mc(r.get('item',{})) for r in group)]
    table+='<tr><th>'+k+'</th>'+''.join(f'<td>{x}</td>' for x in vals)+'</tr>'
p=metrics['editor']['E1_E2']
Path('index.html').write_text('''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SciQ · 30 фрагментов</title><style>
body{margin:auto;padding:28px 18px 80px;max-width:880px;color:#153a34;background:#f6f7f2;font:17px/1.53 system-ui}a{color:#09634f}article,section{background:white;border-radius:16px;padding:20px;margin:18px 0}article{background:#154338;color:white}h1{line-height:1.13}table{width:100%;text-align:left}th,td{padding:9px 5px;border-bottom:1px solid #d5dfd9}section{overflow:auto}summary{cursor:pointer;font-weight:600}details{padding:12px 0;border-bottom:1px solid #d5dfd9}blockquote,aside{margin:12px 0;background:#edf3e9;padding:16px}pre{white-space:pre-wrap}details{overflow-wrap:anywhere}</style>
<b>LectureQuiz　/　SciQ · 30 фрагментов · Tesla T4</b>
<h1>Помогло ли извлечение факта?</h1>
<article>По формату — 12 заданий против 9. После удаления буквенных заглушек — 11 против 8. Подтверждённого преимущества по качеству пока нет.</article>
<p>Архив исходного протокола v6. Все 30 английских текстов совпали с зафиксированной выборкой. Полный результат повторён из кэша без новых запросов к моделям. Генератор Qwen3 4B писал по-русски.</p>
<section><table><tr><th>Метод</th><th>Запросов</th><th>Формат v6</th><th>Без заглушек</th></tr>'''+table+'''</table>
<p>Основное сравнение E1 и E4 ограничено потерями на этапе извлечения связей. Только 2 из 30 фрагментов дошли до E4, один дал полноценный JSON. Это отказ системы на 29 входах. Качество самих вопросов по графу оценить надёжно нельзя. E5 и E6 не пропустили единственного кандидата.</p>
<p>E1 вернул 21 пустой объект. В E2 отсутствовали 2 опорных факта, модель выдала 9 пустых ответов, 6 оборванных JSON и одно задание только с одной альтернативой. В E1 и E2 по одному разобранному заданию содержало A/B/C вместо альтернатив.</p></section>
<p>В ответах о связях встречались переведённые на русский цитаты, а проверка искала буквальное совпадение с английским фрагментом. В других ответах отсутствовала цитата. В v6.1 предлагается указывать номер строки и подставлять её программно.</p><h2>Дополнительное сравнение E1 и E2</h2>
<p>Парный точный тест Мак-Немара для прохождения формата дал p = 0,453. Критерий исключения буквенных заглушек применён дополнительно. Показатель не измеряет корректность ключа или объяснения.</p>
<p>При предварительном разборе одним ИИ без обозначений методов приняты без правок '''+str(p['E1'])+' из 30 у E1 и '+str(p['E2'])+''' из 30 у E2. Критерии — естественный русский язык, один ключ, соответствие источнику, три содержательных неправильных ответа и корректное объяснение. Ключ при разборе был виден. Это субъективная проверка, не оценка независимых преподавателей.</p>
<p><a href="review.html">Слепое сравнение E1 и E4</a>　·　<a href="review12.html">Слепое сравнение E1 и E2</a></p>
<h2>Разбор по фрагментам</h2><section>'''+''.join(section(i) for i in range(30))+'</section></html>')
