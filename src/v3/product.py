"""Publish a separately versioned quiz, keeping the experimental split immutable."""
from pathlib import Path
import json,hashlib,shutil
def read(name):return json.loads(Path(name).read_text())
def dump(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
b=read('bank.json')
b.pop('version')
release=Path('demo')
release.mkdir(exist_ok=True)
for c in b['cards']:
    if c['id'] in ['e5-19','e5-34','n4-25']:
        label,i={'e5-19':('selected',1),'e5-34':('selected',4),'n4-25':('base',19)}[c['id']]
        r=read('run/'+label+'.json')[i]
        assert c['id']==r['id'] and read('decisions.json')[label][i]=='OK'
        c['q']=r['question']
        c['origin']='Qwen 7B · '+('QLoRA' if label=='selected' else 'базовая')
        if c['id']=='e5-19':
            c['why']='Граф представляет объекты вершинами, а отношения между ними — рёбрами.'
    if c['id']=='e5-45':
        c['q']='В лекции указано 1,45 миллиарда параметров. Сколько это миллионов?'
for l,page,topic,quote,calc in [
 ('n4',13,'Предобучение','в оригинальном BERT выбирают около 15% токенов, причём из выбранных 80% заменяют на [MASK]','bert'),
 ('n4',42,'Масштабирование','𝐶 ≃ 6𝑁 𝐷, где 𝑁 число параметров, а 𝐷 число показанных токенов','budget'),
 ('e1',37,'Свёртки','S – сдвиг (stride) P – число элементов заполнения (padding)','conv')]:
    b['cards'].append(dict(lecture=l,id=f'{l}-{page}',page=page,topic=topic,quote=quote,calc=calc))
if Path('../corpus.json').exists():
    corpus=read('../corpus.json')
    for c in b['cards']:assert c['quote'] in corpus[list(b['lectures']).index(c['lecture'])][c['page']-1]
engine=Path('engine.js').read_text().replace('    switch(name){','''    switch(name){
      case 'bert':{
        const n=pick([100,200,300,400,500,600,700,800,900,1000]);
        return task(`В пакете ${n} токенов. Для обучения BERT выбрали ровно 15% позиций. Из выбранных 80% заменили маркером [MASK]. Сколько маркеров добавлено?`,[n*12/100,n*15/100,n*80/100,n*3/100],`Выбрано ${n*15/100} позиций. На маркер заменяют 80% из них, то есть 12% исходного пакета. Ответ — ${n*12/100}.`);
      }
      case 'budget':{
        const n=pick([2,3,4,5]),d=pick([12,24,36,48])*n;
        return task(`По оценке C ≈ 6ND бюджет обучения не меняется. Раньше использовали ${d} млрд токенов. Число параметров умножили на ${n}. Сколько миллиардов токенов доступно теперь?`,[d/n,d,d*n,d-n],`При постоянном произведении ND число токенов уменьшается в тот же раз, в который выросла модель. ${d} / ${n} = ${d/n}.`);
      }
      case 'conv':{
        const w=pick([16,24,32,48,64]),k=pick([3,5,7]);
        return task(`Ширина входа ${w}, ядра — ${k}. Сдвиг равен двум, заполнения нет, дилатация равна единице. Какова ширина выхода свёртки без округления вверх?`,[Math.floor((w-k)/2)+1,Math.floor((w-k)/2),Math.floor((w-k)/2)+2,w-k+1],`Учитываются только полные окна. По формуле ⌊(${w} − ${k}) / 2⌋ + 1 получаем ${Math.floor((w-k)/2)+1}.`);
      }''')
b['version']=hashlib.sha256((engine+dump(b)).encode()).hexdigest()[:12]
(release/'engine.js').write_bytes(engine.encode())
(release/'bank.json').write_bytes(dump(b).encode())
view=Path('view.html').read_text().replace('/*ENGINE*/',engine).replace('/*BANK*/',dump(b).replace('<','\\u003c'))
view=view.replace('Тест по лекции</h1>','Тест по лекции</h1>').replace('Без фамилии выбирается Николенко.', 'Без фамилии выбирается Николенко.').replace('<hr>','<button class="link" id="ai">Вопросы Qwen · CV, лекция 5</button><hr>').replace('course();counts(10);',"""$('ai').onclick=()=>apply('CV лекция 5 5 вопросов вариант 42');
course();counts(10);""")
view=view.replace('Вопросы Qwen · CV','Примеры с Qwen · CV')
(release/'index.html').write_bytes(view.encode())
shutil.copyfile('quiz.js',release/'quiz.js')
print(b['version'])
