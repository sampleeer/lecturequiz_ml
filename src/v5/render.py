"""One standalone demo and one command-line engine share the same JSON bank."""
from pathlib import Path
import json,html,hashlib
from collections import Counter
from sources import load,dump
def encode(bank):
    return json.dumps(bank,ensure_ascii=False,separators=(',',':'))
def card(r):
    opts=r['options'][:]
    key=opts.pop(r['correct'])
    return dict(lecture=r['lecture'],id=r['uid'],topic=r['topic'],page=r['page'],quote=r['quote'],q=r['q'],answers=[key]+opts,why=r['why'],origin='Qwen3 '+r['model'][1]+'B')
def render(cards,folder,about,links=(),index='index.html',cli=True):
    assert cards
    info=load('previous.json')['lectures']
    counts=Counter(c['lecture'] for c in cards)
    meta={k:v for k,v in info.items() if k in counts}
    assert set(meta)==set(counts)
    engine=Path('engine.js').read_text()
    bank=dict(lectures=meta,cards=cards)
    bank['version']=hashlib.sha256((engine+encode(bank)).encode()).hexdigest()[:12]
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    if cli:
        dump(folder/'bank.json',bank)
        for file in ('engine.js','quiz.js'):
            if (folder/file).resolve()!=Path(file).resolve():(folder/file).write_bytes(Path(file).read_bytes())
    def example(lid,n,seed):
        m=meta[lid]
        return f"{m['course']}, лекция {m['number']}, {min(n,counts[lid])} вопр., вариант {seed}".replace('вопр.',{1:'вопрос',2:'вопроса',3:'вопроса',4:'вопроса'}.get(min(n,counts[lid]),'вопросов'))
    first=next(iter(meta))
    second='e1' if 'e1' in meta else list(meta)[-1]
    nav=' '.join(f'<a href="{html.escape(link)}">{html.escape(text)}</a>' for link,text in links)
    template=Path('view.html').read_text().replace('{{FIRST}}',example(first,10,42)).replace('{{SECOND}}',example(second,5,7)).replace('{{NAV}}',nav).replace('{{ABOUT}}',html.escape(about))
    page=template.replace('/*ENGINE*/',engine).replace('/*BANK*/',encode(bank).replace('<','\\u003c'))
    (folder/index).write_text(page)
    return bank
