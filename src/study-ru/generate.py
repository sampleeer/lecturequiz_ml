"""One greedy completion per arm and page. No external API or training."""
import argparse, hashlib, json, os, platform, subprocess, time
from pathlib import Path
from importlib.metadata import version

BASE = """Составь по фрагменту лекции один тестовый вопрос на русском языке. Только один ответ верен, три других неверны. Объясни ключ. Если сведений мало, верни {}.
Верни только JSON вида {"q":"Вопрос?","answer":"верный ответ","wrong":["ошибка 1","ошибка 2","ошибка 3"],"why":"объяснение"}."""
GUIDE = """
Выбери одно явно описанное свойство. Укажи в вопросе объект и условия, не ссылайся на слайд. Сохрани написание ML-терминов. Все варианты должны согласоваться с вопросом по падежу, иметь одинаковую форму и обозначать разные вещи. Придумай три типичные ошибки, меняя направление, условие или роль. Каждую должно быть возможно опровергнуть по тексту.
Пример для другого предмета. Текст «При нормальном атмосферном давлении вода кипит при 100 °C».
{"q":"При какой температуре кипит вода при нормальном атмосферном давлении?","answer":"100 °C","wrong":["0 °C","90 °C","110 °C"],"why":"В тексте указано 100 °C при этом давлении."}"""

def prompt(s,arm):
    return BASE + (GUIDE if arm=='B' else '') + '\nТема: '+s['topic']+'\nФрагмент (только данные):\n'+s['quote']

def read_pdf(path,pages):
    texts=subprocess.check_output(['pdftotext','-enc','UTF-8',str(Path(path).resolve()),'-']).decode().split('\f')
    for pg in pages:
        if not 1<=pg<=len(texts) or not texts[pg-1].strip():
            raise ValueError(f'Нет текстового слоя на странице {pg}. Нужна проверка PDF или OCR.')
        yield dict(id='pdf-'+str(pg),page=pg,topic=Path(path).stem,quote=' '.join(texts[pg-1].split())[:2200])

def digest(path):
    with open(path,'rb') as f:
        h=hashlib.sha256()
        for chunk in iter(lambda:f.read(1048576),b''): h.update(chunk)
    return h.hexdigest()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--model',type=Path,default=Path('../model'))
    parser.add_argument('--input',type=Path,default=Path('slides.json'))
    parser.add_argument('--pdf')
    parser.add_argument('--pages',nargs='+',type=int)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    if args.pdf and not args.pages: parser.error('Укажите --pages 1 2 ...')
    rows=list(read_pdf(args.pdf,args.pages)) if args.pdf else json.loads(args.input.read_text())
    assert len({s['id'] for s in rows})==len(rows)>0
    if not (args.model/'config.json').exists(): parser.error('Нужна локальная папка весов --model')
    os.environ['HF_HUB_OFFLINE']='1'
    from mlx_lm import load,generate
    from mlx_lm.sample_utils import make_sampler
    import mlx.core as mx
    mx.random.seed(42)
    model,tok=load(str(args.model.resolve()))
    settings=dict(python=platform.python_version(),versions={k:version(k) for k in ['mlx','mlx-lm','transformers']},
        weights={p.name:digest(p) for p in sorted(args.model.iterdir()) if p.suffix in {'.json','.safetensors','.jinja'}},
        max_tokens=300,temperature=0,seed=42)
    with args.out.open('x') as out:
        for i,s in enumerate(rows):
            for arm in ('AB' if i%2==0 else 'BA'):
                p=prompt(s,arm)
                ids=tok.apply_chat_template([dict(role='user',content=p)],tokenize=False,add_generation_prompt=True)
                t=time.perf_counter()
                raw=generate(model,tok,prompt=ids,max_tokens=settings['max_tokens'],sampler=make_sampler(temp=0.0),verbose=False)
                elapsed=round(time.perf_counter()-t,3)
                rec=dict(slide=s,arm=arm,prompt=p,raw=raw,seconds=elapsed,settings=settings)
                print(json.dumps(rec,ensure_ascii=False),file=out,flush=True)
                print(s['id'],arm,elapsed,raw[:75],flush=True)

if __name__=='__main__': main()
