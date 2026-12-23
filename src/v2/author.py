"""Generate alternative stems, isolated from the published bank."""
import argparse, json, os, hashlib
from pathlib import Path
os.environ['HF_HUB_OFFLINE']='1'
os.chdir(Path(__file__).resolve().parent)
def inputs(lecture):
    for line in Path('cards.txt').read_text().splitlines():
        if line.startswith('# '):
            current=line[2:]
            continue
        if not line or current!=lecture: continue
        page,topic,quote,q,*rest=line.split('|')
        if q.startswith('@'): continue
        key,b,c,d,why=rest
        yield dict(id=f'{current}-{page}',quote=quote,original=q,key=key,options=[key,b,c,d],why=why)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('lecture')
    parser.add_argument('--out',default='drafts.json')
    args=parser.parse_args()
    rows=list(inputs(args.lecture))
    if not rows:parser.error('Нет такой лекции')
    from mlx_lm import load,generate
    from mlx_lm.sample_utils import make_sampler
    import mlx.core as mx
    mx.random.seed(42)
    model,tok=load('../model')
    for row in rows:
        prompt=('Ты редактор университетского теста. Напиши одну новую формулировку вопроса по-русски. Сохрани задачу, факты, все числа и тип ответа. Не подсказывай ответ. Верни только вопрос без пояснений.\n'
            f"Слайд: {row['quote']}\nИсходный вопрос: {row['original']}\nВерный ответ (не упоминать): {row['key']}\nНовая формулировка:")
        msg=tok.apply_chat_template([dict(role='user',content=prompt)],tokenize=False,add_generation_prompt=True)
        row['prompt_sha256']=hashlib.sha256(msg.encode()).hexdigest()
        row['text']=generate(model,tok,prompt=msg,max_tokens=100,sampler=make_sampler(temp=0)).strip()
        print(row['id'],row['text'],flush=True)
    Path(args.out).write_text(json.dumps(rows,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
