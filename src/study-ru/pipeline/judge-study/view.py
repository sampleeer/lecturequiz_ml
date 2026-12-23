from analyze import ROOT, MODELS, getlog, rows, summary, pack
from pathlib import Path
import argparse

def build(folder):
    rs=rows(getlog(folder/'gemma.jsonl'))
    data=dict(items=rs,scores=summary(rs))
    page=(ROOT/'view.in').read_text().replace('/*PAYLOAD*/',pack(data).replace('<','\\u003c'))
    (folder/'index.html').write_text(page)
    versions=data['scores']['workflow']['gemma']['after_guards']
    quiz=[dict(slide=r['slide'],item=r['item']) for r in rs if r['version'] in versions and r['reference']['ready']]
    if quiz:
        template=(ROOT.parent/'app.html.in').read_text()
        template=template.replace('if(teacher)start();', '''setNav=()=>{nav.innerHTML='<a href="index.html">Сравнение судей</a>'};quiz();''')
        template=template.replace("if(!teacher)nav.querySelector('button').disabled=true","")
        template=template.replace('Это кандидаты после автоматической проверки. Ключи требуют подтверждения преподавателем.','Показаны только задания, которые ранее ИИ оценил как пригодные без правок и которые прошли маршрут с Gemma. Экспертной проверки пока нет.')
        payload=dict(mode='demo',quizzes=[quiz])
        (folder/'preview.html').write_text(template.replace('/*DATA*/',pack(payload).replace('<','\\u003c')))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=ROOT/'results')
    build(p.parse_args().out)
