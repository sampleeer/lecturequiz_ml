"""Automatic term--group graph, with per-edge slide provenance."""
import re,argparse
from extract import D,R,read,write,windows
def fold(s):
    return re.sub('[‐‑‒–—−]', '-', re.sub(r'\bкеш\b','кэш',s.casefold().replace('ё','е')))
def norm(s):
    return re.sub(r'[^а-яa-z0-9+#]','',fold(s))
def evidence(term,fragment):
    parts=re.findall('[а-яa-z0-9+#]+',fold(term))
    if not parts:return False
    return bool(re.search(r'(?<![\w+#])'+r'[\s-]*'.join(map(re.escape,parts))+r'(?![\w+#])',fold(fragment)))
def spelling(t,fragment):
    # Preserve the case and hyphens used by the lecturer.
    parts=re.findall('[а-яa-z0-9+#]+',fold(t))
    match=re.search(r'(?<![\w+#])'+r'[\s-]*'.join(map(re.escape,parts))+r'(?![\w+#])',fold(fragment))
    return fragment[match.start():match.end()] if match else t
def acronym(t):
    parts=re.findall('[а-яa-z0-9]+',fold(t))
    return ''.join(w[0] for w in parts) if len(parts)>=3 else ''
def equivalent(a,b):
    return norm(a)==norm(b) or (len(norm(a))>=3 and norm(a)==acronym(b)) or (len(norm(b))>=3 and norm(b)==acronym(a))
def good(t):
    return (2<=len(norm(t))<=52 and len(t.split())<=6 and bool(re.search('[a-zа-я]',fold(t)))
            and not re.search(r'[<>{}=;:/]',t) and norm(t) not in {'and','the','for','with','или','это','название','термин','if','et','al','net','of','by','from','на','для'})
# Latin labels in Russian text, including mixed acronyms, plus Russian bullet items.
TOKEN=r'(?<![\w-])(?:[A-Za-z]{2,}-[А-Яа-яЁё]+|[A-Za-z][A-Za-z0-9]*(?:[-‑][A-Za-z0-9]+)*\+*)(?![\w+-])'
def structural(pages):
    for deck,ls in pages.items():
        for j,t in enumerate(ls,1):
            pid=f'{deck}-{j}'
            head,sep,body=t.partition('•')
            head=head.strip()
            if sep and 4<=len(head)<=58:
                first=body.strip().split('•')[0]
                # Skip citations, expanded English glosses and formula variables.
                raw=re.sub(r'\([^)]*(?:19|20)\d\d[^)]*\)|\([^)]* [^)]*\)|[A-Z][a-z]+ et al[.]',' ',first)
                for match in re.finditer(TOKEN,raw):
                    label=match.group()
                    if not good(label) or re.fullmatch('[A-Za-z]\d+',label):continue
                    end=raw[match.end():]
                    caps=sum(ch.isupper() for ch in label)
                    if caps<2 and not end.startswith(('(',':')) and match.start()!=0 and not raw[:match.start()].rstrip().endswith(('–','—')):continue
                    if re.match(r' [A-Za-z]{2}',end) and caps<2:continue
                    if not re.search('[А-Яа-я]',head) or norm(head)==norm(label):continue
                    yield pid,'раздел',head,label
                # Same Russian title stem followed by an English entity.
                m=re.match(r'^([А-Яа-яёЁ ]{6,})\s+('+TOKEN+r')',head)
                if m:yield pid,'шаблон',m[1],m[2]
            for part in t.split('•'):
                phrases=[x.strip() for x in re.split(r',\s+|\s+и\s+',part.split('–')[-1])]
                if len(phrases)>=3 and sum(bool(re.fullmatch(TOKEN,x)) for x in phrases)>=3:
                    for x in phrases:
                        if good(x) and re.fullmatch(TOKEN,x):
                            yield pid,'список',pid,x
            for m in re.finditer(TOKEN,t):
                term=m.group()
                bits=re.findall(r'[A-Z]+(?=[A-Z][a-z]|$)|[A-Z][a-z]+',term)
                if len(bits)>=2 and len(bits[-1])>=3 and term.endswith(bits[-1]):
                    yield pid,'суффикс',bits[-1],term
def build(pages,outputs):
    rejected=[]
    nodes={}
    links={}
    def add(pid,mode,cat,t):
        deck=pid.split('-')[0]
        if not good(t) or not norm(cat):return
        if mode=='модель' and re.search(r'одиноч|прочие|другие|остальн|разное|без катег|авторы|отдельн|имена|негрупп',fold(cat)):return
        node=deck+':'+norm(t)
        gid=deck+':'+mode+':'+norm(cat)
        if node==deck+':'+norm(cat) and mode=='модель':return
        obj=nodes.setdefault(node,dict(label=t,deck=deck,pages=[],groups=[]))
        if pid not in obj['pages']:obj['pages'].append(pid)
        if gid not in obj['groups']:obj['groups'].append(gid)
        group=links.setdefault(gid,dict(label=cat,mode=mode,deck=deck,terms={}))
        refs=group['terms'].setdefault(node,[])
        if pid not in refs:refs.append(pid)
    for k,window in windows(pages):
        for line in outputs.get(k,'').splitlines():
            cols=[v.strip(' •*\t`"«»;.') for v in line.strip().strip('|').split('|')]
            cat=re.sub(r'^[-\d.) ]+','',cols[0])
            if len(cols)<2 or not cat or len(cat)>75:continue
            for label in cols[1:]:
                found=[i for i,t in window.items() if good(label) and evidence(label,t)]
                if not found:rejected.append(dict(window=k,term=label,category=cat))
                for i in found:add(i,'модель',cat,spelling(label,window[i]))
    for row in structural(pages):add(*row)
    return dict(nodes=nodes,groups=links,rejected=rejected)
def lookup(graph,deck,answer,mode='all'):
    nodes=graph['nodes']
    key=deck+':'+norm(answer)
    if key not in nodes:return []
    candidates={}
    for gid in nodes[key]['groups']:
        g=graph['groups'][gid]
        if mode=='rules' and g['mode']=='модель':continue
        if mode=='model' and g['mode']!='модель':continue
        for other,refs in g['terms'].items():
            if other==key or equivalent(nodes[other]['label'],answer):continue
            entry=candidates.setdefault(other,dict(text=nodes[other]['label'],weight=0,via=[]))
            entry['weight']+={'модель':5,'раздел':2,'шаблон':3,'список':3,'суффикс':1}[g['mode']]/max(1,len(g['terms'])/6)
            entry['via'].append(dict(group=gid,source=g['terms'][key],target=refs))
    return sorted(candidates.values(),key=lambda x:(-x['weight'],norm(x['text'])))
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--deck')
    parser.add_argument('--answer')
    parser.add_argument('--mode',choices=['rules','all','model'],default='all')
    p=parser.parse_args()
    pages=read(D/'pages.json')
    graph=build(pages,{} if p.mode=='rules' else read(R/'taxonomy.json'))
    if p.answer and p.deck:
        hits=lookup(graph,p.deck,p.answer,p.mode)
        for h in hits[:6]:print(h['text'],h['via'])
        if len(hits)<3:print('Меньше трёх соседей. Нужна проверка или генерация дополнительных вариантов.')
    else:
        write(R/('rules.json' if p.mode=='rules' else 'graph.json'),graph)
        print(len(graph['nodes']),'nodes,',len(graph['groups']),'groups,',len(graph['rejected']),'unverified entries')
if __name__=='__main__':main()
