import re,random,json,hashlib
def prompt(r):
    return ('Составь по отрывку один самостоятельный вопрос на русском языке. Ответом должно быть заданное понятие. '
            'Не упоминай ответ в вопросе. Не ссылайся на текст или слайд. Напиши только вопрос.\n'
            'Раздел: '+r['topic']+'\nОтрывок: '+r['quote']+'\nОтвет: '+r['answer'])
def norm(s):return ' '.join(s.lower().replace('ё','е').split())
def issues(q,r):
    flags=[]
    if not (24<=len(q)<=245 and q.count('?')==1 and q.endswith('?') and '\n' not in q):flags.append('format')
    if len(re.findall('[а-яё]',q,re.I))<15 or re.search('[一-鿿]',q):flags.append('language')
    if any(re.search(r'(?<!\w)'+re.escape(norm(a))+r'(?!\w)',norm(q)) for a in [r['answer']]+r['wrong']):flags.append('leak')
    if re.search(r'(?i)в (?:данном |этом |приведённом )?(?:тексте|отрывке|фрагменте)|на слайде|(?:ключ|ответ|вопрос)\s*:|\b(\w+)(?: \1){2}',q):flags.append('meta')
    if set(re.findall(r'\b\d+\b',q))-set(re.findall(r'\b\d+\b',r['quote'])):flags.append('number')
    return flags
def package(r,q,origin):
    opts=[r['answer']]+r['wrong']
    assert len(set(map(norm,opts)))==4
    random.Random(r['id']+'42').shuffle(opts)
    return dict(id=r['id'],lecture=r['lecture'],page=r['page'],question=q,options=opts,correct=opts.index(r['answer']),
                quote=r['quote'],explanation='Основание для ответа «'+r['answer']+'» — «'+r['quote']+'».',origin=origin)
def dataset(rows):
    used=set()
    out=[]
    for r in rows:
        q=r['teacher']
        if not issues(q,r) and norm(q) not in used:
            out.append(package(r,q,'teacher'));used.add(norm(q))
    return out
