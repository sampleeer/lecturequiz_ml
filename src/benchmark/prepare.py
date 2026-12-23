from pathlib import Path
import hashlib,json,random
def write(name,obj):
    Path(name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
def digest(x):
    return hashlib.sha256(x.encode()).hexdigest()
raw=Path('sciq-validation-100.json').read_text()
pool={}
for r in json.loads(raw)['rows']:
    x=r['row']
    s=x['support'].strip()
    if 160<=len(s)<=900 and len(set(x[k].strip().lower() for k in ('correct_answer','distractor1','distractor2','distractor3')))==4:
        pool.setdefault(' '.join(s.lower().split()),r)
selected=sorted(pool.values(),key=lambda x:digest('42:'+str(x['row_idx'])))[:30]
assert len(selected)==30
data=[dict(id='sciq-val-'+str(r['row_idx']),topic='Естественные науки',quote=r['row']['support'].strip()) for r in selected]
write('inputs.json',data)
write('reference.json',{d['id']:r['row'] for d,r in zip(data,selected)})
write('manifest.json',dict(url='https://datasets-server.huggingface.co/rows?dataset=allenai%2Fsciq&config=default&split=validation&offset=0&length=100',sha256=digest(raw),eligible=len(pool),ids=[d['id'] for d in data]))
v6=Path('../v6')
nb=json.loads((v6/'LectureQuiz_v6.ipynb').read_text())
nb['cells'][0]['source']=['# SciQ · парный пилот на 30 фрагментах\n','Генерация по английскому тексту на русском языке. Основное сравнение E1 и E4. Ключей и эталонных вопросов в ноутбуке нет. Для оценки скачайте архив после выполнения ячеек.']
cell=nb['cells'][2]
cell['source']=(''.join(cell['source']).rsplit('\nslides=',1)[0]+'\nslides='+repr(data)).splitlines(True)
last=nb['cells'][3]
last['source']=''.join(last['source']).replace('lecture_v6_gpu.zip','sciq30.zip').replace('run6','sciq30').splitlines(True)
for c in nb['cells'][2:]:compile(''.join(c['source']),'cell','exec')
write('SciQ30.ipynb',nb)
print(len(pool),len(data))
