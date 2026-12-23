from rank import BASE, R, read, items, sha
import json
from html import escape as h
def doc(title,body):
    return '''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>''' + title + '''</title><style>
*{box-sizing:border-box}body{margin:0 auto;padding:32px 18px;max-width:980px;background:#f3f5f8;font:16px/1.5 system-ui;color:#162e46}h1{font-size:clamp(25px,4vw,36px);line-height:1.16;margin:12px 0}article,header{padding:clamp(14px,3vw,26px);border:1px solid #dfe4eb;background:white;border-radius:16px;margin:16px 0}small,a,summary{color:#335875}h2{font-size:20px;margin:8px 0}summary,button{cursor:pointer}button,select{font:inherit;border:1px solid #afbfcc;background:white;color:inherit;padding:8px;border-radius:7px;max-width:100%}button.active,.cta{background:#104867;color:white}button:hover{border-color:#104867}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{text-align:right;padding:8px 4px;border-bottom:1px solid #dee5ec}th:first-child,td:first-child{text-align:left}section{display:flex;gap:8px;align-items:center;flex-wrap:wrap;padding:9px 0;border-bottom:1px solid #edf1f5}span{border-radius:6px;padding:5px 8px;overflow-wrap:anywhere}b{margin-right:8px}.P{background:#d7f2e7;color:#125541}.K{background:#ffdfda;color:#8b2519}.U{background:#f7eaca;color:#734814}.W{background:#e8edf5;color:#465466}details{margin:10px 0}nav{background:#f3f5f8;position:sticky;top:0;padding:10px 0}article{scroll-margin:80px}.term{flex:1;min-width:145px}blockquote{margin:12px 0;padding-left:14px;border-left:3px solid #bdd0de;overflow-wrap:anywhere}p{margin:10px 0} .line{overflow:auto}
</style><body><small>LECTUREQUIZ　 /　 ML НА РУССКОМ</small><h1>''' + title + '</h1>'+body+'</body></html>'
G=dict(P='Правдоподобный',W='Слабый',K='Риск второго ключа',U='Не подтверждён')
def card(i,x):
    return f'<article id="{i}"><small>{i}</small><h2>{h(x["q"])}</h2><p>Ключ <b>{h(x["answer"])}</b></p><details><summary>Фрагмент слайда</summary><blockquote>{h(x["quote"])}</blockquote></details>'
def build():
    review={(r['id'],r['text']):r for r in json.loads((BASE/'review.json').read_text())}
    summary=read('summary.json')
    names=['Три сразу','Ошибки студента','Словарь','Девять и отбор','Гибрид']
    s='<header>12 одинаковых вопросов · 36 мест для вариантов в каждом методе<p>Предварительная разметка ИИ. Эксперты и студенты пока не участвовали.</p><div class="line"><table><tr><th>Метод</th><th>Удачные<br>варианты</th><th>Удачные<br>тройки</th><th>Задания<br>с риском</th></tr>'
    for m,v in summary.items():
        s+=f'<tr><td>{m} · {names[int(m[1])]}</td><td>{v["P"]}/36</td><td>{v["full"]}/12</td><td>{v["risk"]}/12</td></tr>'
    s+='</table></div><p>Тройка засчитывается, если все три варианта правдоподобны, различаются и не дублируют ключ по словарю. Цвет показывает оценку варианта.</p><section>'+''.join(f'<span class="{g}">{label}</span>' for g,label in G.items())+'</section></header>'
    s+='<nav><select aria-label="Перейти к вопросу" onchange="location.hash=this.value"><option value="">Перейти к вопросу…</option>'+''.join(f'<option value="{i}">{h(i+" · "+x["answer"])}</option>' for i,x in items().items())+'</select></nav>'
    for i,arms in read('results.json').items():
        s+=card(i,items()[i])
        for m,v in arms.items():
            s+=f'<section><b>{m}</b>'
            for t in v['selected']:
                a=review[i,t]
                s+=f'<span class="{a["grade"]}" title="{h(a["why"])}">{h(t)}</span>'
            s+='</section>'
        s+='<details><summary>Отбор в E4 и причины оценок</summary>'
        for c in arms['E4']['pool']:
            a=review[i,c['text']]
            s+=f'<p><b>{h(c["text"])}</b>{c["origin"]} · {c["status"]}<br><small>{h(a["why"])}</small></p>'
        s+='</details></article>'
    (R/'index.html').write_text(doc('Как меняются дистракторы',s))
    pairs=read('candidates.json')
    s='''<p>Оцените каждый вариант отдельно. Удачный вариант неверен, относится к вопросу и отражает понятную ошибку. Отметьте риск, если возможна ещё одна трактовка ключа. Для сомнительного названия выберите «Не подтверждён».</p>
<nav><b id="progress"></b> <button class="cta" id="save">Скачать JSON</button> <small id="status"></small></nav>'''
    for i,x in items().items():
        s+=card(i,x)
        for j,r in enumerate(pairs):
            if r['id']==i:
                s+=f'<section data-j="{j}"><b class="term">{h(r["text"])}</b>'+''.join(f'<button data-g="{g}">{label}</button>' for g,label in G.items())+'</section>'
        s+='</article>'
    s+='''<script>const rows=DATA, key='lecturequiz-'+KEY;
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
    (R/'blind.html').write_text(doc('Оценка вариантов ответа',s))
if __name__=='__main__':build()
