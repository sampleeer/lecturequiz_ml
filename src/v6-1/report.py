from audit import *
import re,html
def objects(raw):
    for m in re.finditer(r'\{',raw):
        try:obj=json.JSONDecoder().raw_decode(raw[m.start():])[0]
        except ValueError:continue
        if isinstance(obj,dict):yield obj
def graphs():
    text=Path('../v6/experiment.py').read_text()
    import ast
    prefix=ast.literal_eval(next(l.split('=',1)[1] for l in text.splitlines() if l.strip().startswith('graph_prompt=')))
    for r in s:
        raw=c[old.trace([a['model'],'author',prefix+r['topic']+'\n'+r['quote']])]
        ee=[e for o in objects(raw) for e in o.get('edges',[]) if isinstance(e,list) and all(isinstance(t,str) and t.strip() for t in e)]
        confirmed=[e for e in ee if len(e)==4 and len(e[3])>=6 and e[3] in r['quote']]
        yield dict(id=r['id'],raw=raw,three=sum(len(e)==3 for e in ee),four=sum(len(e)==4 for e in ee),direct=bool(old.decode(raw).get('edges')),confirmed=confirmed)
if __name__=='__main__':
    gg=list(graphs())
    print('graph', {k:sum(bool(g[k]) for g in gg) for k in ('three','four','direct','confirmed')})
    print([(g['id'],len(g['confirmed'])) for g in gg if g['confirmed']])
    def good(x):
        return bool(x) and not any(w.strip().upper() in ['A','B','C','D'] for w in x['wrong'])
    print('strict',paired(*[[good(v.get('item')) for v in st[k]] for k in ['E1','E2']]))
    print([(k,s[i]['id']) for k,i,x in blind() if not good(x)])
    save('extracted.json',gg)
    esc=html.escape
    htmlrows=''
    for i,r in enumerate(s):
        htmlrows+=f'<details><summary>{r["id"]} · {esc(r["topic"])} · связей с цитатой {len(gg[i]["confirmed"])}</summary><blockquote>{esc(r["quote"])}</blockquote>'
        for k in ('E1','E2'):
            record=st[k][i]
            htmlrows+='<h3>'+k+'</h3>'
            x=record.get('item')
            if x:
                htmlrows+='<b>'+esc(x['q'])+'</b><p>Ключ — '+esc(x['answer'])+'</p><p>Альтернативы — '+esc(' / '.join(x['wrong']))+'</p><p>'+esc(x['why'])+'</p>'
                if not good(x):htmlrows+='<strong>Отказ v6.1 — буквенные заглушки</strong>'
            else:htmlrows+='<p>'+('Пропуск до генерации' if not record else 'Пустой ответ или ошибка формата')+'</p>'
        htmlrows+='<details><summary>Ответ модели при извлечении связей</summary><pre>'+esc(gg[i]['raw'])+'</pre></details></details>'
    Path('index.html').write_text('''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>LectureQuiz · Проверка запуска</title><style>
body{max-width:870px;margin:auto;padding:30px 16px 70px;background:#f6f7f2;color:#123b34;font:17px/1.53 system-ui}a{color:#08634c}section,article{background:white;border-radius:16px;padding:20px;margin:18px 0}article{background:#154338;color:white}details{border-bottom:1px solid #d5dfd9;padding:12px 0}summary{cursor:pointer;font-weight:600}blockquote{margin:12px 0;padding:16px;background:#eef3eb}pre{white-space:pre-wrap}section{overflow-wrap:anywhere}table{width:100%;text-align:left}td,th{padding:7px}strong{color:#a53621}</style>
<b>LectureQuiz　/　v6 · Tesla T4</b><h1>Что получилось на 30 фрагментах лекций</h1>
<article>Исходный запуск полностью воспроизведён из кэша. Модель не получила возможности создать задания по связям. Сравнение основного метода E4 с E1 пока невозможно.</article>
<section><table><tr><th>Этап</th><th>Вызовы генератора вопросов</th><th>Формат v6</th><th>Без заглушек</th></tr>
<tr><td>E1 · прямой запрос</td><td>30</td><td>20</td><td>16</td></tr><tr><td>E2 · с фактом</td><td>23</td><td>21</td><td>21</td></tr></table>
<p>Знаменатель для всех долей — 30. У E2 семь пропусков из-за отсутствия подтверждённой цитаты. Первичная парная проверка формата даёт 8 побед E2, 7 побед E1, p = 1,00. После исключения буквенных заглушек получаем 10 против 5, p = 0,302. Вторая проверка добавлена после просмотра результатов. Обе оценивают структуру, а не пригодность задания.</p>
<a href="original-review.html">Оценить 41 задание без названия метода</a></section>
<h2>Почему остановилась генерация по связям</h2>
<p>Парсер ожидал JSON без дополнительных пояснений и ровно четыре поля у каждой связи. У 22 страниц нашлись тройки без цитаты. Из вложенных JSON удалось извлечь 13 связей с точной цитатой на 6 страницах. Это повторный разбор. В исходном запуске все 30 страниц были пропущены для E3 и E4, E5 и E6 нечего было проверять. Смысл восстановленных связей не оценивался.</p>
<h2>Вывод по каждой странице</h2><section>'''+htmlrows+'</section></html>')
