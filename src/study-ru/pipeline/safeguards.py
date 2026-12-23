"""Post-pilot diagnostics. Never overwrite the original decisions."""
import re
from itertools import combinations
from evaluate import norm

def quantity_pairs(text):
    """Only compare two coordinated descriptions with the same surrounding words."""
    text=norm(text)
    pattern=r'\b(много|мало)\s+([а-яa-z-]+)(?:\s+([а-яa-z-]+))?\s+и\s+(много|мало)\s+([а-яa-z-]+)\b'
    m=re.search(pattern,text)
    if not m or re.search(r'\bне\b',text):return None
    return (text[:m.start()],m[3],tuple(sorted(((m[1],m[2]),(m[4],m[5])))),text[m.end():])

def warnings(x):
    notes=[]
    q=norm(x['q'])
    a=norm(x['answer'])
    short=re.sub(r'\s*\([^()]*\)\s*$','',a).strip()
    if short!=a and len(short)>=3 and re.search(r'(?<!\w)'+re.escape(short)+r'(?!\w)',q):
        notes.append('Ключ без уточнения в скобках встречается в вопросе.')
    if re.search(r'\bкакой из (?:перечисленных|следующих) (?:операций|функций|моделей|сетей)\b',q):
        notes.append('Проверьте согласование «какой / какая» с существительным.')
    opts=[a,*map(norm,x['wrong'])]
    for i,j in combinations(range(4),2):
        pairs=quantity_pairs(opts[i])
        if pairs and pairs==quantity_pairs(opts[j]):
            notes.append(f'Варианты {i+1} и {j+1} повторяют две характеристики в другом порядке.')
    return notes

def screen(result):
    for row in result.values():
        for r in [row['baseline'],*row['attempts']]:
            r['warnings']=warnings(r['proposal']) if r['status']=='ok' else []
        r=row['attempts'][-1]
        row['safe_candidate']=bool(row['accepted']) and not r['warnings']
    return result
