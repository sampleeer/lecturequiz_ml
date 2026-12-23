"""Rebuild the study from the local cache. Only short extracts travel to Colab."""
import re, json, hashlib
from pathlib import Path
from collections import Counter
def dump(p,data):Path(p).write_text(json.dumps(data,ensure_ascii=False,indent=2))
def load(f):return json.loads(Path(f).read_text())
def select(corpus,lectures):
    """Split pages at bullets. Keep only intact propositions, deduplicate similar slides."""
    ans=[]
    for lid,pages in zip(lectures,corpus):
        items=[]
        for i,p in enumerate(pages,1):
            if i==1:continue
            bits=[]
            for b in re.split('[•●▪]',p):
                b=re.sub('Название данного слайда|данного слайда|Название','',b)
                b=re.sub(r'\s+\d{1,3}$','',b.strip()).strip()
                if len(b)<31 or len(b)>355 or len(re.findall('[а-яё]',b))<17:continue
                if re.search(r'https?|@|[<>]|\.ru\b|\b(лекци|курс|заняти|домашн|задани|студент|экзамен|балл|семинар|фамили|проект|вопрос|итмо|дедлайн|лаборатор|зач[её]т|сегодня|преподавател|объявлени|рисунк|извин|дальше|задават|слайд)\w*|[一-龥]|[𝑎-𝟿].*[𝑎-𝟿].*[𝑎-𝟿]|\.\.\.|\?$',b,re.I):continue
                if b.count('(')!=b.count(')'):continue
                if b not in p:continue
                bits.append(b)
            if not bits:continue
            def score(s):
                return (2*bool(re.search(r'[a-zA-Z]{2,}',s))+2*bool(re.search(r'[-—–]|использ|означа|называ|служит|требу|состоит|позвол|за сч[её]т|чтобы|помог|алгоритм|функци|вычисл|применя',s,re.I))
                      +min(2,len(s)/70)-3*bool(re.search('^(Он|Это|Для этого|Они|Она|Так|Его|Здесь|Что|Эти|Вот|Ещё)\\b',s))-2*s.endswith(':'))
            focal=max(bits,key=score)
            context=' • '.join(x for x in bits if x!=focal)[:220].rsplit(' ',1)[0] if sum(map(len,bits))>len(focal)+220 else ' • '.join(x for x in bits if x!=focal)
            title=p.split('•')[0].strip()[:65] if '•' in p else ''
            if not title.isupper() or len(title)>55:title=lectures[lid]['title']
            items.append(dict(id=lid+'-'+str(i),lecture=lid,page=i,topic=title,quote=focal,context=context,score=round(score(focal),3)))
        ranked=[]
        for r in sorted(items,key=lambda r:-r['score']):
            if any(r['quote'][:38].lower()==a['quote'][:38].lower() for a in ranked):continue
            ranked.append(r)
        ans.extend(ranked)
    return ans
if __name__=='__main__':
    bank=load('../v4/demo/bank.json')
    docs=load('../corpus.json')
    rows=select(docs,bank['lectures'])
    dump('pool.json',rows)
    print(Counter(r['lecture'] for r in rows))
    for k,n in [('n1',29),('n3',8),('e1',8)]:
        for r in [r for r in rows if r['lecture']==k][:n]:print(r['id'],r['quote'][:90])
