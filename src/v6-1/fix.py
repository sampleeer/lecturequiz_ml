from pathlib import Path
import json
def decode(raw):
    import re
    # Ignore surrounding explanations, but never invent missing fields.
    for block in re.findall(r'```(?:json)?\s*(.*?)```',raw,re.S|re.I)+[raw]:
        for m in re.finditer(r'\{',block):
            try:obj=json.JSONDecoder().raw_decode(block[m.start():])[0]
            except ValueError:continue
            if isinstance(obj,dict) and any(k in obj for k in ('q','edges','fact','subject')):return obj
    return {}
def valid_mc(x):
    import re
    if not all(isinstance(x.get(f),str) and x[f].strip() for f in ('q','answer','why')):return False
    if not x['q'].strip().endswith('?') or not isinstance(x.get('wrong'),list) or len(x['wrong'])!=3:return False
    opts=[x['answer']]+x['wrong']
    if not all(isinstance(s,str) and s.strip() for s in opts):return False
    norm=[' '.join(s.casefold().strip(' .!?').split()) for s in opts]
    return len(set(norm))==4 and all(norm) and not any(re.fullmatch(r'[abcdабвг]|(?:вариант|ошибка|ответ) ?[1234]',s) for s in norm[1:])
def segments(s):
    import re
    return [p.strip() for p in re.split(r'•|(?<=[.!?])\s+(?=[А-ЯA-Z])',s) if len(p.strip())>=6] or [s]
def graph_request(r):
    parts=segments(r['quote'])
    return ('Верни только JSON без Markdown и пояснений. Найди одну конкретную связь понятий в одной строке. '
        'Поля subject и object — две разные дословные подстроки выбранной строки на языке оригинала. '
        'Поле relation — короткая связь по-русски. Поле line — целый номер выбранной строки. '
        'Форма JSON {"subject":"...","relation":"...","object":"...","line":1}. При отсутствии связи верни {}.\n'
        +'\n'.join(f'{j}. {p}' for j,p in enumerate(parts,1)))
def extract(g,r):
    parts=segments(r['quote'])
    n=g.get('line')
    if type(n)!=int or not 1<=n<=len(parts):return []
    vals=[g.get(k) for k in ('subject','relation','object')]
    if not all(isinstance(x,str) and x.strip() and x.strip()!='...' for x in vals):return []
    x,y,z=map(str.strip,vals);p=parts[n-1]
    if x.casefold()==z.casefold() or x not in p or z not in p or p not in r['quote']:return []
    return [[x,y,z,p]]
