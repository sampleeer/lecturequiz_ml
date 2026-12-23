from publish import *
from results import write,verdicts
from notebook import build
import tempfile
from experiment import run_study
def test_protocol(tmp):
    # Synthetic fixture for flow, parsing, repair and cache. No model metrics.
    source=[dict(topic='demo',quote='Пробный пример.')]
    def gen(prompts):
        def fake(p):
            if p.startswith('Выдели'):return dict(fact='Пробный пример',evidence='Пробный пример')
            if p.startswith('Извлеки'):return dict(edges=[['тест','тип','пример','Пробный пример']])
            return dict(q='Что дано?',answer='Пример',wrong=['Разбор','Текст' if 'Исправь' not in p else 'Рецензия','Вывод'],why='Это пример.')
        return [json.dumps(fake(p)) for p in prompts]
    def judge(prompts):return [dict(Пример='A',Текст='C').get(p.split('ответ: ')[-1].split('\n')[0],'B') for p in prompts]
    res=run_study(source,gen,judge,tmp,'synthetic')['stages']
    assert not res['E5'][0]['passed'] and res['E6'][0]['passed']
    assert run_study(source,None,None,tmp,'synthetic')['stages']==res
def verify():
    if not __debug__:raise SystemExit('Запустите без -O')
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d)
        bank,s=publish(folder)
        write(folder)
        dump(folder/'LectureQuiz_v6.ipynb',build())
        for f in folder.iterdir():assert Path(f.name).read_bytes()==f.read_bytes(),f.name
        print('Rebuild OK',len(list(folder.iterdir())))
        print('Synthetic test only')
        test_protocol(folder/'mock')
    assert len(verdicts())==49
    subprocess.run(['node','check.js'],check=True)
    for f in Path('.').glob('??-*-42.json'):subprocess.run(['node','quiz.js','--verify',str(f)],check=True)
if __name__=='__main__':verify()
