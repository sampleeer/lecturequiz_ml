"""The small curated dictionary supplies concepts. Attach edges only for unambiguous text anchors."""
from sources import *
from itertools import combinations
def extract(slides):
    edges=[]
    for line in Path('facts.tsv').read_text().splitlines():
        group,a,b,head,tail=line.split('\t')
        matches=[s for s in slides if all(t.casefold() in s['quote'].casefold() for t in (a,b))]
        if len(matches)==1:
            edges.append(dict(head=head,relation='характеристика',tail=tail,group=group,source=matches[0]['id'],anchors=[a,b]))
    return edges

def match_tasks(edges,source):
    cases=load('scenarios.json')
    for e in edges:
        if e['source']!=source:continue
        family=[a for a in edges if a['group']==e['group']]
        # A distractor is a different concept with its own supported association.
        others=[a for a in family if a['head']!=e['head'] and a['tail']!=e['tail']]
        if len({a['head'] for a in family if a['tail']==e['tail']})!=1:continue
        for triple in combinations(others,3):
            group=[e,*triple]
            if len({a['head'] for a in group})!=4 or len({a['tail'] for a in group})!=4:continue
            q='Какое понятие лучше всего соответствует описанию «'+e['tail']+'»?'
            q=cases.get(e['head'],q)
            if any(a['head'].casefold() in q.casefold() for a in group):continue
            def explain(a):
                return f"{a['head']} — {a['tail']}. Стр. {a['source'].split('-')[1]}."
            notes=[explain(a) for a in group]
            yield dict(q=q,answers=[a['head'] for a in group],why=notes[0],feedback=notes,
                evidence=notes[1:],edges=[a['head'] for a in group])

def taxonomy(src):
    import re
    groups=re.findall(r'\((?:One|Two)-Stage\) – ([^•]+)',src['quote'])
    if len(groups)!=2:return
    single,double=[[t.strip() for t in group.split(',')] for group in groups]
    if set(single)&set(double):return
    for target,other,kind,wrong in [(single,double,'одностадийных','двухстадийных'),(double,single,'двухстадийных','одностадийных')]:
        for key in target:
            for opts in combinations(other,3):
                answers=[key,*opts]
                notes=[f'{t} входит в семейство {kind if t==key else wrong} детекторов.' for t in answers]
                yield dict(q=f'Какая модель относится к семейству {kind} детекторов объектов?',
                    answers=answers,why=notes[0],feedback=notes,evidence=['Список из лекции для этой категории — '+', '.join(target)+'.'])

def checked(v):
    a=v['answers']
    norm=[' '.join(x.casefold().replace('ё','е').split()) for x in a]
    return (len(set(norm))==len(a)==len(v['feedback'])==4 and all(norm)
            and v['q'].endswith('?') and v['q'].count('?')==1 and all(v['feedback']) and bool(v['why']))
