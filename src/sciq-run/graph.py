from audit import *
import re,html
def objects(raw):
    for m in re.finditer(r'\{',raw):
        try:obj=json.JSONDecoder().raw_decode(raw[m.start():])[0]
        except ValueError:continue
        if isinstance(obj,dict):yield obj
def graphs():
    text=Path('experiment.py').read_text()
    import ast
    prefix=ast.literal_eval(next(l.split('=',1)[1] for l in text.splitlines() if l.strip().startswith('graph_prompt=')))
    for r in s:
        raw=c[old.trace([a['model'],'author',prefix+r['topic']+'\n'+r['quote']])]
        ee=[e for o in objects(raw) for e in o.get('edges',[]) if isinstance(e,list) and all(isinstance(t,str) and t.strip() for t in e)]
        confirmed=[e for e in ee if len(e)==4 and len(e[3])>=6 and e[3] in r['quote']]
        yield dict(id=r['id'],raw=raw,three=sum(len(e)==3 for e in ee),four=sum(len(e)==4 for e in ee),direct=bool(old.decode(raw).get('edges')),confirmed=confirmed)
