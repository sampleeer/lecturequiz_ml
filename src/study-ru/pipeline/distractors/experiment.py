import json,sys,argparse
from pathlib import Path
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent))
from inference import Engine,write,sha

def items():
    sources={s['id']:s for s in json.loads((BASE.parent/'slides.json').read_text())}
    return {i:dict(q=q,answer=a,quote=sources[i]['quote']) for i,a,q in
            (line.split('\t') for line in (BASE/'items.tsv').read_text().splitlines())}

def prompt(x,method):
    spec={'E0':'Верни ровно три варианта. Только JSON-массив строк ["...","...","..."].',
          'E1':'Предположи три РАЗНЫЕ ошибки рассуждения студента. Для каждой дай краткую причину путаницы (до 8 слов) и соответствующий неверный ответ. Только JSON-массив из трёх объектов вида {"error":"...","answer":"..."}.',
          'E3':'Верни девять разных вариантов на выбор редактору. Только JSON-массив из 9 строк.'}
    return f"""Ты составляешь тест по машинному обучению на русском языке.
Слайд: {x['quote']}
Вопрос: {x['q']}
Правильный ответ: {x['answer']}
Предложи правдоподобные, но однозначно неверные ответы того же типа и стиля, что и ключ. Только реальные термины. Исключи синонимы ключа и повторы. Не добавляй пояснений в сам вариант.
{spec[method]}"""

def generate(replay=False):
    data=items()
    engine=Engine(BASE/'run',BASE/'../../../v5/weights',BASE/'../../../model',replay)
    for m,n in [('E0',110),('E1',265),('E3',205)]:
        output=engine.run(m,{i:prompt(x,m) for i,x in data.items()},limit=n)
        write(BASE/'run'/f'{m}.json',output)
    write(BASE/'run/items.json',data)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--replay',action='store_true')
    generate(p.parse_args().replay)
