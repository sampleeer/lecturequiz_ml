"""Blind solver. Both the label and the original source are hidden from the solver."""
import os,json,sys,hashlib
from pathlib import Path
os.environ['HF_HUB_OFFLINE']='1'
os.chdir(Path(__file__).resolve().parent)
import mlx.core as mx
from mlx_lm import load
model,tok=load('../model')
mx.random.seed(42)
letters='ABCD'
ids=[tok.encode(x,add_special_tokens=False) for x in letters]
assert all(len(x)==1 for x in ids)
def solve(question,options):
    votes=[]
    for offset in range(4):
        order=[(offset+i)%4 for i in range(4)]
        prompt='Выбери единственный верный ответ. Напиши только его латинскую букву A, B, C или D.\n'+question+'\n'+'\n'.join(letters[j]+'. '+options[i] for j,i in enumerate(order))
        msg=tok.apply_chat_template([dict(role='user',content=prompt)],tokenize=True,add_generation_prompt=True)
        logits=model(mx.array([msg]))[0,-1,mx.array([i[0] for i in ids])].astype(mx.float32)
        probs=mx.softmax(logits).tolist()
        votes.append(order[probs.index(max(probs))])
    return votes
cards={r['id']:r for r in json.load(open('cards.json')) if r['split']=='test'}
rows=[dict(id=c['id'],model='reference',source='reference',question=c['question']) for c in cards.values()]
rows+=[dict(id=c['id'],model='empty',source='empty',question='') for c in cards.values()]
for file in sys.argv[1:]:rows+=json.load(open(file))
cachefile=Path('votes.json')
cache=json.loads(cachefile.read_text()) if cachefile.exists() else {}
for row in rows:
    c=cards[row['id']]
    key=hashlib.sha256(json.dumps([row['question'],c['options']],ensure_ascii=False).encode()).hexdigest()
    if key not in cache:
        cache[key]=solve(row['question'],c['options'])
        cachefile.write_text(json.dumps(cache,indent=2))
    hits=cache[key].count(c['correct'])
    print(row['model'],row['source'],c['id'],hits,flush=True)
