from html import escape as h
import json
from extract import read,write,D,R
from inference import sha
from graph_auto import norm,lookup
from compare_auto import inputs as items
def doc(title,body):
    return '''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>''' + title + '''</title><style>
*{box-sizing:border-box}body{margin:0 auto;padding:32px 18px;max-width:980px;background:#f3f5f8;font:16px/1.5 system-ui;color:#162e46}h1{font-size:clamp(25px,4vw,36px);line-height:1.16;margin:12px 0}article,header{padding:clamp(14px,3vw,26px);border:1px solid #dfe4eb;background:white;border-radius:16px;margin:16px 0}small,a,summary{color:#335875}h2{font-size:20px;margin:8px 0}summary,button{cursor:pointer}button,select{font:inherit;border:1px solid #afbfcc;background:white;color:inherit;padding:8px;border-radius:7px;max-width:100%}button.active,.cta{background:#104867;color:white}button:hover{border-color:#104867}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{text-align:right;padding:8px 4px;border-bottom:1px solid #dee5ec}th:first-child,td:first-child{text-align:left}section{display:flex;gap:8px;align-items:center;flex-wrap:wrap;padding:9px 0;border-bottom:1px solid #edf1f5}span{border-radius:6px;padding:5px 8px;overflow-wrap:anywhere}b{margin-right:8px}.P{background:#d7f2e7;color:#125541}.K{background:#ffdfda;color:#8b2519}.U{background:#f7eaca;color:#734814}.W{background:#e8edf5;color:#465466}details{margin:10px 0}nav{background:#f3f5f8;position:sticky;top:0;padding:10px 0}article{scroll-margin:80px}.term{flex:1;min-width:145px}blockquote{margin:12px 0;padding-left:14px;border-left:3px solid #bdd0de;overflow-wrap:anywhere}p{margin:10px 0} .line{overflow:auto}
</style><body><small>LECTUREQUIZ　 /　 ML НА РУССКОМ</small><h1>''' + title + '</h1>'+body+'</body></html>'
G=dict(P='Правдоподобный',W='Слабый',K='Риск второго ключа',U='Не подтверждён')
def card(i,x):
    return f'<article id="{i}"><small>{i}</small><h2>{h(x["q"])}</h2><p>Ключ <b>{h(x["answer"])}</b></p><details><summary>Фрагмент слайда</summary><blockquote>{h(x["quote"])}</blockquote></details>'
def blind():
    pairs=read(R/'pairs.json')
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
METHODS={'E0':'Прямая генерация','E2':'Ручной граф','E4':'Ручной гибрид','S2':'Правила','L2':'Группы Qwen','A2':'Общий автограф','N4':'Отбор без графа','A4':'Гибрид с автографом'}
METHODS.update(A2='Автоматический граф',A4='Гибрид с автоматическим графом')
def browse():
    graph=read(R/'graph.json')
    pages=read(D/'pages.json')
    sources=read(D/'sources.json')
    options=[]
    refs={}
    for k,obj in sorted(graph['nodes'].items()):
        deck,label=obj['deck'],obj['label']
        hits=lookup(graph,deck,label)
        options.append(f'<option value="{h(k)}">{h(deck)} · {h(label)} ({len(hits)})</option>')
        refs[k]=[dict(text=hit['text'],via=[dict(label=graph['groups'][v['group']]['label'],mode=graph['groups'][v['group']]['mode'],a=v['source'],b=v['target']) for v in hit['via']]) for hit in hits]
    data=dict(refs=refs,pages={f'{k}-{j}':p for k,v in pages.items() for j,p in enumerate(v,1)},titles={k:v['title'] for k,v in sources.items()})
    return f'''<header><h2>Проверить связи по слайдам</h2><p>{len(refs)} терминов с учётом лекций · {len(graph['groups'])} групп · {len(data['pages'])} слайд</p>
    <select id="term" aria-label="Термин и количество соседей">{''.join(options)}</select>
    <p id="subtitle"></p><div id="neighbors"></div><small>Откройте название соседа, чтобы увидеть цитаты. Совместное упоминание не гарантирует, что вариант неверен.</small></header>'''+'''<script>
const data=DATA, sel=document.getElementById('term'), box=document.getElementById('neighbors')
function add(parent,tag,text){const e=document.createElement(tag);e.textContent=text;parent.appendChild(e);return e}
function update(){
 box.replaceChildren()
 const links=data.refs[sel.value]
 document.getElementById('subtitle').textContent=data.titles[sel.value.split(':')[0]]+' · '+links.length+' соседей'
 if(!links.length)add(box,'p','Нет других терминов в группе')
 links.forEach((v,j)=>{
 const b=add(box,'details','');add(b,'summary',(j<3?'● ':'')+v.text)
 for(const edge of v.via){
 add(b,'b',edge.label+' · '+edge.mode)
 for(const k of [...new Set([edge.a[0],edge.b[0]])])add(b,'blockquote',k+' · '+data.pages[k])
 }
 })
}
if(data.refs['n1:nadam'])sel.value='n1:nadam'
sel.onchange=update;update()
</script>'''.replace('DATA',json.dumps(data,ensure_ascii=False).replace('<','\\u003c'))
def main():
    blind()
    s='<p>Граф строится отдельно по каждой лекции. Ниже можно проверить, почему два термина попали в одну группу.</p>'+browse()
    marks={(r['id'],r['text']):r for r in read(D/'audit.json')}
    results=read(R/'results.json')
    summary=read(R/'summary.json')
    s+='<p>Предварительная оценка ИИ. Знаменатель включает пропущенные варианты. Риск означает, что возможна вторая трактовка ответа.</p>'
    for split,name in [('pilot','Исходные лекции'),('transfer','Другие лекции')]:
        s+='<article><h2>'+name+'</h2><div class="line"><table><tr><th>Метод</th><th>Собрано<br>троек</th><th>Удачные<br>варианты</th><th>Удачные<br>тройки</th><th>Задания<br>с риском</th></tr>'
        for m,v in summary[split].items():
            n=v['n']
            s+=f'<tr><td>{m} · {METHODS[m]}</td><td>{v["complete"]}/{n}</td><td>{v["P"]}/{3*n}</td><td>{v["full"]}/{n}</td><td>{v["risk"]}/{n}</td></tr>'
        s+='</table></div></article>'
    s+='<section>'+''.join(f'<span class="{g}">{label}</span>' for g,label in G.items())+'</section>'
    s+='<nav><select aria-label="Вопрос" onchange="location.hash=this.value"><option value="">Перейти к вопросу…</option>'+''.join(f'<option value="{i}">{h(i+" · "+x["answer"])}</option>' for i,x in items().items())+'</select></nav>'
    for i,x in items().items():
        s+=card(i,x)
        for m in METHODS:
            if m not in results[i]:continue
            ds=results[i][m]
            s+=f'<section><b title="{METHODS[m]}">{m}</b>'
            for t in ds:
                a=marks[i,t]
                s+=f'<span class="{a["grade"]}" title="{h(a["why"])}">{h(t)}</span>'
            s+='<small>нет варианта</small>'*(3-len(ds))+'</section>'
        s+='<details><summary>Обоснование оценок</summary>'
        for t in dict.fromkeys(t for ds in results[i].values() for t in ds):
            s+=f'<p><b>{h(t)}</b>{h(marks[i,t]["why"])}</p>'
        s+='</details></article>'
    (R/'index.html').write_text(doc('Граф понятий из лекций',s))
if __name__=='__main__':main()
