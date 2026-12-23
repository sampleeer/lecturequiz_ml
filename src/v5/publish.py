from additional import *
from edits import replacements,themes
from render import render,card
from review import save_sheet
from report import report
import subprocess
def emit(out):
    out.mkdir(exist_ok=True,parents=True)
    records,stats=experiment()
    grouped=[r for r in records if r['open']]
    fixed=[r for r in records if not r['open']]
    demo=[];pure=[]
    assert len(replacements)==len(themes)==30
    for src,topic in zip(read('study.json')['open'],themes):
        rid=src['id']
        eligible=[r for r in grouped if r['id']==rid and r['accepted']]
        if eligible:
            choice=max(eligible,key=lambda r:(r['passed'],r['score']))
            original=card(choice)
            original['topic']=topic
            original['origin']+=' · отбор ИИ без правок'
            pure.append(original)
        if rid in KEEP:
            assert eligible
            demo.append(original)
        else:
            q,answers,why=replacements[rid]
            demo.append(dict(**{k:src[k] for k in ('lecture','page','quote')},topic=topic,id=rid+'/edit',q=q,answers=answers,why=why,origin='Редакторская версия · ИИ'))
    info=read('previous.json')
    nav=[('index.html','Практикум'),('direct.html','Без правок'),('lab.html','Эксперимент'),('review.html','Оценить вслепую'),('archive.html','Все 11 лекций v4')]
    def links(file):return [r for r in nav if r[0]!=file]
    b=render(demo,out,'Задания по трём лекциям. Из 30 вопросов '+str(sum(not x['id'].endswith('/edit') for x in demo))+' взяты из ответов моделей без правок. Остальные подготовлены при редактуре. Источник указан в разборе.',links('index.html'))
    render(pure,out,'Только исходные вопросы моделей, прошедшие редакторскую проверку ИИ. По одному на страницу. Тест собирается локально из сохранённых текстов.',links('direct.html'),'direct.html',False)
    render(info['cards'],out,'Архив v4 по 11 лекциям. Здесь также есть задачи с изменяемыми числовыми параметрами.',links('archive.html'),'archive.html',False)
    dump(out/'metrics.json',stats)
    dump(out/'evaluation.json',records)
    save_sheet(records,out)
    for k in ['n1','n3','e1']:
        n=10 if k=='n1' else 5
        raw=subprocess.check_output(['node','quiz.js',f"{k}-{n}-42-"+b['version']],cwd=out)
        (out/f'{k}-{n}-42.json').write_bytes(raw)
    report(records,stats,demo,pure,b['version'],out)
    return stats
KEEP=set('n1-37 n1-69 n1-95 n1-101 e1-79 e1-105 e1-129 e1-137 n3-94 n3-103'.split())
if __name__=='__main__':emit(Path('.'))
