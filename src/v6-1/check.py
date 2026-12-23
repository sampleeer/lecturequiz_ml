from pathlib import Path
import tempfile,json,nbformat,zipfile,score
for name in ['LectureQuiz_v61.ipynb','SciQ30_v61.ipynb']:
    nb=nbformat.read(name,4)
    nbformat.validate(nb)
    env={}
    exec(nb.cells[2].source,env)
    compile(nb.cells[3].source,'gpu','exec')
    assert env['decode']('Вводная\n```json\n{"q":"Что?"}\n```\nИтог')['q']=='Что?'
    assert not env['valid_mc'](dict(q='Как?',answer='1',wrong=['A','B','C'],why='Разбор'))
    assert env['extract'](dict(subject='x',object='z',line=1,relation='r'),dict(quote='x and y'))==[]
    with tempfile.TemporaryDirectory() as d:
        def mock(jobs):
            out=[]
            for j in jobs:
                if j.startswith('Выдели'):x={}
                elif 'Поле line' in j:
                    p=j.split('\n1. ')[1].split('\n')[0]
                    x=dict(subject=p[:3],object=p[-3:],relation='пример',line=1)
                else:x=dict(q='Тест?',answer='верно',wrong=['один','два','три'],why='пример')
                out.append(json.dumps(x))
            return out
        result=env['run_study'](env['slides'],mock,lambda jobs:['C']*len(jobs),d,{'test':1})
        assert result==env['run_study'](env['slides'],None,None,d,{'test':1})
        with zipfile.ZipFile(d+'/test.zip','w') as f:f.write(d+'/experiment.json','experiment.json')
        keys,data=score.sheet(d+'/test.zip')
        assert len(keys)==60
        print(name,'synthetic OK')
