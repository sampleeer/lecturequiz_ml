from pathlib import Path
import json,nbformat
def make(source,dest,tag):
    b=nbformat.read(source,4)
    code=b.cells[2].source
    code=code[:code.index('def decode(')]+Path('fix.py').read_text()+'\n'+code[code.index('def trace('):]
    code=code[:code.index('    graph_prompt=')]+"""    graphs=list(map(decode,call('author',[graph_request(r) for r in slides])))
    gs=[extract(g,r) for g,r in zip(graphs,slides)]
    failed=[i for i,x in enumerate(gs) if not x]
    retries=call('author',[graph_request(slides[i])+'\\nСтрого скопируй subject и object из одной строки. Заполни все четыре поля именованного объекта.' for i in failed])
    for i,raw in zip(failed,retries):gs[i]=extract(decode(raw),slides[i])
    print('Связи с проверенными подстроками',sum(map(bool,gs)),'из',len(gs),flush=True)
"""+code[code.index('    def grounded'):]
    code=code[:code.index('    def edges(')]+code[code.index('    fs='):]
    code=code.replace("    gs=[edges(g,r) for g,r in zip(graphs,slides)]","").replace('Только JSON {"q":"вопрос?","answer":"ответ","wrong":["A","B","C"],"why":"краткое объяснение"}.','Верни только JSON с полями q, answer, wrong, why. Поле wrong — массив из трёх разных содержательных неверных ответов без буквенных меток. Кратко, до 12 слов в каждом ответе, до 25 в объяснении.')
    code=code.replace("    result=dict(model=model_id","    result=dict(protocol='6.1',model=model_id")
    b.cells[2].source=code
    b.cells[3].source=b.cells[3].source.replace('max_new_tokens=310','max_new_tokens=420').replace('run6','run61').replace('lecture_v6_gpu.zip','lecture_v61_gpu.zip').replace('sciq30','sciq30v61')
    b.cells[0].source='# '+tag+' · v6.1\n30 фрагментов. E1 и E4 сравниваются попарно. E1–E4 показывают прохождение формата. E5 и E6 — только диагностика судьи. Если связей мало, отдельно сообщайте число пропусков. При повторном запуске используйте чистую среду GPU.'
    nbformat.validate(b)
    env={}
    exec(compile(code,'study','exec'),env)
    compile(b.cells[3].source,'gpu','exec')
    assert len(env['slides'])==30
    nbformat.write(b,dest)
    return env
if __name__=='__main__':
    make('../v6/LectureQuiz_v6.ipynb','LectureQuiz_v61.ipynb','Лекции')
    make('../benchmark/SciQ30.ipynb','SciQ30_v61.ipynb','SciQ')
