"""Reproducible, source-bound question drafting on Apple Silicon."""
import argparse,os,json,subprocess,re,hashlib
from pathlib import Path
from prepare import task
os.environ['HF_HUB_OFFLINE']='1'
os.chdir(Path(__file__).resolve().parent)
def write(path,rows):
    Path(path).write_text(json.dumps(rows,ensure_ascii=False,indent=2))
def errors(q,c):
    flags=[]
    if not (20<=len(q)<=270 and q.count('?')==1 and q.endswith('?') and '\n' not in q):flags.append('format')
    if len(re.findall('[а-яё]',q,re.I))<12:flags.append('language')
    if re.search(r'\[(?:X|MASK)\]|(?:вопрос|ответ|ключ)\s*:',q,re.I):flags.append('template')
    key=c['options'][c['correct']]
    if len(key)>1 and re.search(r'(?<!\w)'+re.escape(key)+r'(?!\w)',q,re.I):flags.append('leak')
    return flags
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('query',nargs='?')
    parser.add_argument('--benchmark',action='store_true')
    parser.add_argument('--base',action='store_true')
    args=parser.parse_args()
    if args.benchmark:
        cards=[c for c in json.loads(Path('cards.json').read_text()) if c['split']=='test']
        label='local-base' if args.base else 'local-selected'
    else:
        if not args.query:parser.error('Укажите запрос')
        quiz=json.loads(subprocess.check_output(['node','quiz.js',args.query]))
        cards=quiz['items']
        label=quiz['code']+('-base' if args.base else '-local')
    from mlx_lm import load,generate
    from mlx_lm.sample_utils import make_sampler
    import mlx.core as mx
    mx.random.seed(42)
    model,tok=load('../model',adapter_path=None if args.base else 'local-adapter')
    out=[]
    for c in cards:
        p=task(c,c['quote'])
        message=tok.apply_chat_template([dict(role='user',content=p)],tokenize=False,add_generation_prompt=True)
        q=generate(model,tok,prompt=message,max_tokens=88,sampler=make_sampler(temp=0)).strip()
        row=dict(id=c['id'],model=label,source='oracle',page_id=c['id'],prompt=p,question=q,errors=errors(q,c))
        if not args.benchmark:row.update(original=c['question'],options=c['options'],correct=c['correct'],page=c['page'],quote=c['quote'])
        out.append(row)
        print(c['id'],q,flush=True)
    write(label+'.json',out)
if __name__=='__main__':main()
