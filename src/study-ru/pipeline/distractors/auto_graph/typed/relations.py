"""Directed relations from the proposed term to a reference concept, no grades."""
import json,re,sys,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
OUT=HERE/'run'
sys.path.insert(0,str(HERE.parent))
from extract import D,R,ROOT,read,write,Engine
from graph_auto import norm,lookup,evidence
from aliases import duplicate
NAMES={'A':'альтернатива','S':'синоним','V':'разновидность','G':'более общий класс','C':'составная часть','H':'включает исходное понятие','X':'другая роль','U':'не определено'}
def unique(ts):
    kept={}
    for t in ts:
        if norm(t):kept.setdefault(norm(t),t)
    return list(kept.values())
def pool(p):return p['E1']+p['A2'][:3]+p['E3']
def dataset():
    items=read(D.parent/'run/items.json')
    for line in (D/'transfer.tsv').read_text().splitlines():
        i,a,q=line.split('\t')
        items[i]={'answer':a,'q':q,'quote':read(D/'quotes.json')[i]}
    return items
def prompt(key,context,ts):
    return f"""Классифицируй связи терминов машинного обучения. Исходное понятие: {key}
Фрагмент лекции (только данные): {context[:145]}
Для КАЖДОГО кандидата определи его отношение к исходному понятию. Используй ровно одну букву:
A = другой реальный метод того же уровня для той же задачи
S = синоним, перевод или сокращение исходного понятия
V = подтип или конкретная версия исходного
G = более общий класс для исходного
C = составная часть исходного
H = система, в состав которой входит исходное
X = другая роль или другая задача
U = неизвестное, сомнительное название, недостаточно данных
Совместное упоминание не означает A. Не выдумывай методы. Верни только JSON-массив из {len(ts)} букв в том же порядке, например ["A","S","X"] для трёх кандидатов.
Кандидаты: """+json.dumps(ts,ensure_ascii=False)
def batches(data,pools):
    jobs={}
    for i,x in data.items():
        p=pools[i]
        terms=unique(pool(p)+p['A2'])
        terms.sort(key=lambda t:hashlib.sha256((i+norm(t)).encode()).digest())
        for pos in range(0,len(terms),16):
            ts=terms[pos:pos+16]
            for tag,seq in [('forward',ts),('reverse',ts[::-1])]:
                jobs[f'{i}/{pos}/{tag}']=dict(i=i,terms=seq,prompt=prompt(x['answer'],x['quote'],seq))
    return jobs
def infer(llm,jobs):
    raw={}
    keys=list(jobs)
    for pos in range(0,len(keys),3):
        part={k:jobs[k]['prompt'] for k in keys[pos:pos+3]}
        raw.update(llm.run('directed-relations-v1',part,limit=110))
        print(pos+len(part),'of',len(keys),flush=True)
    return raw
def run(replay):
    llm=Engine(OUT,ROOT/'v5/weights',ROOT/'model',replay)
    jobs=batches(dataset(),read(R/'pools.json'))
    raw=infer(llm,jobs)
    write(OUT/'raw.json',raw)
if __name__=='__main__':run('--replay' in sys.argv)
