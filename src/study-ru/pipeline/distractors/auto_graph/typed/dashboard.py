from html import escape as h
from evaluate_typed import *
from inference import sha
items=dataset
def doc(title,body):
    return '''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>''' + title + '''</title><style>
*{box-sizing:border-box}body{margin:0 auto;padding:32px 18px;max-width:980px;background:#f3f5f8;font:16px/1.5 system-ui;color:#162e46}h1{font-size:clamp(25px,4vw,36px);line-height:1.16;margin:12px 0}article,header{padding:clamp(14px,3vw,26px);border:1px solid #dfe4eb;background:white;border-radius:16px;margin:16px 0}small,a,summary{color:#335875}h2{font-size:20px;margin:8px 0}summary,button{cursor:pointer}button,select{font:inherit;border:1px solid #afbfcc;background:white;color:inherit;padding:8px;border-radius:7px;max-width:100%}button.active,.cta{background:#104867;color:white}button:hover{border-color:#104867}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{text-align:right;padding:8px 4px;border-bottom:1px solid #dee5ec}th:first-child,td:first-child{text-align:left}section{display:flex;gap:8px;align-items:center;flex-wrap:wrap;padding:9px 0;border-bottom:1px solid #edf1f5}span{border-radius:6px;padding:5px 8px;overflow-wrap:anywhere}b{margin-right:8px}.P{background:#d7f2e7;color:#125541}.K{background:#ffdfda;color:#8b2519}.U{background:#f7eaca;color:#734814}.W{background:#e8edf5;color:#465466}details{margin:10px 0}nav{background:#f3f5f8;position:sticky;top:0;padding:10px 0}article{scroll-margin:80px}.term{flex:1;min-width:145px}blockquote{margin:12px 0;padding-left:14px;border-left:3px solid #bdd0de;overflow-wrap:anywhere}p{margin:10px 0} .line{overflow:auto}
</style><body><small>LECTUREQUIZ　 /　 ML НА РУССКОМ</small><h1>''' + title + '</h1>'+body+'</body></html>'
G=dict(P='Правдоподобный',W='Слабый',K='Риск второго ключа',U='Не подтверждён')
def card(i,x):
    return f'<article id="{i}"><small>{i}</small><h2>{h(x["q"])}</h2><p>Ключ <b>{h(x["answer"])}</b></p><details><summary>Фрагмент слайда</summary><blockquote>{h(x["quote"])}</blockquote></details>'
def blind():
    pairs=read(OUT/'pairs.json')
    s='''<p>Оцените каждый вариант отдельно. Удачный вариант неверен, относится к вопросу и отражает понятную ошибку. Отметьте риск, если возможна ещё одна трактовка ключа. Для сомнительного названия выберите «Не подтверждён».</p>
<nav><b id="progress"></b> <button class="cta" id="save">Скачать JSON</button> <small id="status"></small></nav>'''
    for i,x in items().items():
        s+=card(i,x)
        for j,r in enumerate(pairs):
            if r['id']==i:
                s+=f'<section data-j="{j}"><b class="term">{h(r["text"])}</b>'+''.join(f'<button data-g="{g}">{label}</button>' for g,label in G.items())+'</section>'
        s+='</article>'
    s+='''<script>const rows=DATA, key='lecturequiz-typed-'+KEY;
let grades={};try{grades=JSON.parse(localStorage.getItem(key)||'{}')}catch{}
function paint(){
 document.querySelectorAll('section').forEach(el=>el.querySelectorAll('button').forEach(b=>{
 const on=grades[el.dataset.j]===b.dataset.g;b.classList.toggle('active',on);b.setAttribute('aria-pressed',String(on))}))
 const count=rows.filter((r,j)=>grades[j]).length
 document.getElementById('progress').textContent=count+' / '+rows.length
 document.getElementById('save').disabled=count!==rows.length
}
document.querySelectorAll('section button').forEach(b=>b.onclick=()=>{
 grades[b.parentElement.dataset.j]=b.dataset.g
 try{localStorage.setItem(key,JSON.stringify(grades))}catch{document.getElementById('status').textContent='Браузер не сохраняет черновик'}
 paint()
})
document.getElementById('save').onclick=()=>{
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(rows.map((r,j)=>({...r,grade:grades[j]})),null,2)],{type:'application/json'}));a.download='reviewer.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)
};paint()</script>'''.replace('KEY',json.dumps(sha(pairs))).replace('DATA',json.dumps(pairs,ensure_ascii=False).replace('<','\\u003c'))
    (OUT/'blind.html').write_text(doc('Оценка вариантов ответа',s))
def table(scores):
    s='<div class="line"><table><tr><th>Метод</th><th>Выдано</th><th>Удачные<br>варианты</th><th>Удачные<br>тройки</th><th>Задания<br>с риском</th></tr>'
    for m in ['E0','A2','T2','A4','T4','D4','G4','F4','B4','R4']:
        a=scores[m];n=a['n']
        s+=f'<tr><td>{m} · {METHODS[m]}</td><td>{a["slots"]}/{3*n}</td><td>{a["P"]}/{3*n}</td><td>{a["full"]}/{n}</td><td>{a["risk"]}/{n}</td></tr>'
    return s+'</table></div>'
def main():
    blind()
    grades={(r['id'],r['text']):r for r in read(HERE/'audit.json')}
    metadata=read(OUT/'stats.json')
    results=read(OUT/'results.json')
    summary=read(OUT/'summary.json')
    edges=read(OUT/'typed.json')
    pages=read(D/'pages.json')
    s='''<style>
    td,th{font-size:14px}td:first-child{min-width:145px}nav{display:flex;gap:8px;flex-wrap:wrap}
    small{overflow-wrap:anywhere}select{font-size:15px}details details{background:#f4f7fa;padding:10px;border-radius:8px}
    .key{background:#123d56;color:white}article[hidden]{display:none}
    </style>'''
    s+=f'<header><h2>Проверка на 20 вопросах</h2><p>{metadata["edges"]} пар «ключ — кандидат». Два порядка списка дали одинаковую метку для {metadata["agree"]} из {metadata["valid"]} пар с двумя разобранными ответами.</p>'
    s+='<p>Оценки ИИ, без преподавателей. Пропуски остаются в знаменателе. В черновиках могут быть непроверенные варианты. Подсветка показывает оценку качества дистрактора, тип связи указан ниже.</p>'
    for k,label in [('all','Все вопросы'),('pilot','Исходные 12'),('transfer','Дополнительные 8')]:
        s+=f'<details {"open" if k=="all" else ""}><summary>{label}</summary>{table(summary[k])}</details>'
    s+='</header><section>'+''.join(f'<span class="{g}">{label}</span>' for g,label in G.items())+'</section>'
    s+='<nav><select aria-label="Вопрос" id="pick">'+''.join(f'<option value="{i}">{h(i+" · "+x["answer"])}</option>' for i,x in items().items())+'</select><button id="prev">Назад</button><button id="next">Дальше</button></nav>'
    codes={**NAMES,'?':'ошибка формата или конфликт'}
    for i,x in items().items():
        s+=card(i,x)
        for m in ['E0','A2','T2','A4','T4','D4','G4','F4','B4','R4']:
            ds=results[i][m]
            s+=f'<section><b title="{METHODS[m]}">{m}</b>'
            for t in ds:
                a=grades[i,t]
                s+=f'<span class="{a["grade"]}" title="{h(a["why"])}">{h(t)}</span>'
            if len(ds)<3:s+=f'<small>Пропущено {3-len(ds)}</small>'
            s+='</section>'
        s+='<h2>Связи кандидатов с ключом</h2><p>Откройте термин, чтобы увидеть оба порядка, тип по названию и подтверждение из слайдов.</p>'
        for k,e in edges[i].items():
            mlist=[m for m,vs in results[i].items() if any(norm(t)==k for t in vs)]
            name=codes[e['name_code']] if 'name_code' in e else 'вне группы для проверки'
            s+=f'<details class="edge"><summary>{h(e["text"])} · {name}</summary><p>Метки в прямом и обратном порядке — {codes[e["forward"]]} / {codes[e["reverse"]]}. Итог — {codes[e["relation"]]}.</p>'
            if e['rule']:s+='<p>Применено правило написания или версии.</p>'
            if 'named' in e:s+=f'<p>По названию — {codes[e["named"]]}. С учётом правил — {name}.</p>'
            if mlist:s+=f'<p>Выбрали {", ".join(mlist)}</p>'
            mark=next((grades[i,t] for vs in results[i].values() for t in vs if norm(t)==k),None)
            if mark:s+=f'<p><b>{G[mark["grade"]]}</b>{h(mark["why"])}</p>'
            if not e['pages']:s+='<small>Написание не найдено в сохранённых фрагментах лекции.</small>'
            for ref in e['pages'][:2]:
                d,pg=ref.split('-')
                s+=f'<blockquote>{h(ref)} · {h(pages[d][int(pg)-1])}</blockquote>'
            s+='</details>'
        s+='</article>'
    s+='''<script>
const select=document.getElementById('pick')
function show(){
 document.querySelectorAll('article').forEach(el=>el.hidden=el.id!==select.value)
 document.getElementById('prev').disabled=select.selectedIndex===0
 document.getElementById('next').disabled=select.selectedIndex===select.length-1
}
select.onchange=show;document.getElementById('next').onclick=()=>{select.selectedIndex++;show()}
document.getElementById('prev').onclick=()=>{select.selectedIndex--;show()}
select.value='n3-20';show()
</script>'''
    (OUT/'index.html').write_text(doc('Типы связей между терминами',s))
if __name__=='__main__':main()
