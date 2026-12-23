"""Offline v4 diagnostic. Regenerate the sampled rows and attach the frozen AI review by id."""
from pathlib import Path
import csv, json, zipfile, hashlib, html, collections
from statistics import median
here=Path(__file__).resolve().parent
v4=here.parent/'v4'
def load(name):return json.loads((v4/name).read_text())
with zipfile.ZipFile(v4/'lecture_v4.zip') as archive:
    train,after=[json.loads(archive.read(k+'.json')) for k in ('train','after')]
assert hashlib.sha256(json.dumps(train,sort_keys=True).encode()).hexdigest()=='ccfe0c15f6260e9fdb1770965e335e5e110fb5810fffbf4196a1de6776ddf2de'
def key(r):return r['options'][r['correct']]
def n_words(rows):return collections.Counter(len(key(r).split()) for r in rows)
extended=load('extended.json')
assert extended[:len(train)]==train
assert n_words(train)=={1:478} and n_words(extended)=={1:500} and n_words(after)=={1:6,2:7}
print('Tokens separated by spaces',n_words(train),n_words(extended),n_words(after))
print('Initial word count',sum(r['question'].split()[0] in ('Какой','Какую','Какие','Какое','Какая') for r in train))
print('Median quote length',median(len(r['quote'].split()) for r in train),median(len(r['quote'].split()) for r in after))
sample=sorted(train,key=lambda r:hashlib.sha256(('audit42/'+r['id']).encode()).digest())[:40]
labels=list(csv.reader((here/'review.tsv').read_text().splitlines(),delimiter='\t'))
assert [r['id'] for r in sample]==[t[0] for t in labels]
names={'conflict':'Расхождение по смыслу','context':'Не хватает условий','edit':'Нужна правка текста','ok':'Явного конфликта не видно'}
def card(i,r,category,note):
    esc=html.escape
    opts=''.join('<li'+(' class="chosen"' if j==r['correct'] else '')+'>'+esc(o)+'</li>' for j,o in enumerate(r['options']))
    return f"""<article data-group="{category}"><div class="tag">{i:02} / 40　·　{r['id']}　·　{names[category]}</div>
    <h3>{esc(r['question'])}</h3><ul>{opts}</ul><p>{esc(note)}</p>
    <details><summary>Фрагмент со страницы {r['page']}</summary><blockquote>{esc(r['quote'])}</blockquote></details></article>"""
counts=collections.Counter(t[1] for t in labels)
assert counts==dict(conflict=11,context=9,edit=11,ok=9)
print(counts,collections.Counter(r['lecture'] for r in sample))
blocks=[card(i,r,k,note) for i,(r,(_,k,note)) in enumerate(zip(sample,labels),1)]
template=(here/'template.html').read_text()
result=template.replace('<!--ROWS-->','\n'.join(blocks))
(here/'index.html').write_text(result)
