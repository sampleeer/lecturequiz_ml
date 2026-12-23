"""Non-generative local triage. The working tables and source documents remain untouched."""
import csv, json, hashlib, subprocess, re, sys, unicodedata
from pathlib import Path
from collections import Counter, defaultdict
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parent
def digest(p):
    sha=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):sha.update(chunk)
    return sha.hexdigest()
def pages(p):
    raw=subprocess.run(['pdftotext','-enc','UTF-8',str(p),'-'],capture_output=True,check=True,timeout=90).stdout.decode('utf-8')
    texts=raw.split('\f')
    if texts and not texts[-1].strip():texts.pop()
    return texts
def tokens(s):
    return re.findall('[a-zа-я0-9]+',unicodedata.normalize('NFKC',s).casefold().replace('ё','е'))
def grams(s):
    words=tokens(s)
    if len(words)<12:return set()
    return set(zip(words,words[1:],words[2:],words[3:]))
class Index:
    def __init__(self):
        self.by_word=defaultdict(list)
        self.sizes={}
    def add(self,key,seq):
        for j,s in enumerate(seq,1):
            terms=grams(s)
            for term in terms:self.by_word[term].append((key,j))
            self.sizes[key,j]=len(terms)
    def matches(self,s):
        terms=grams(s)
        cnt=Counter(v for term in terms for v in self.by_word.get(term,()))
        for key,n in cnt.items():
            ratio=n/(len(terms)+self.sizes[key]-n)
            if ratio>=0.7:yield key,round(ratio,3)
def save(p,columns,rows):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        out=csv.writer(f,delimiter='\t')
        out.writerow(columns);out.writerows(rows)
def run(src,prefix):
    known=json.loads((PROJECT/'v3/bank.json').read_text())['lectures']
    corpus=json.loads((PROJECT/'corpus.json').read_text())
    idx=Index()
    seen={}
    for (name,meta),seq in zip(known.items(),corpus,strict=True):
        assert meta['pages']==len(seq)
        idx.add(name,seq);seen[meta['sha256']]=name
    rows=[];overlaps=[]
    paths=sorted(p for p in src.rglob('*') if p.is_file() and p.suffix.lower()=='.pdf' and not p.name.startswith('.'))
    for i,p in enumerate(paths,1):
        name=f'{prefix}-{i:02d}'
        sha=digest(p)
        dup=seen.get(sha,'')
        seen.setdefault(sha,name)
        try: seq=pages(p)
        except (subprocess.CalledProcessError,subprocess.TimeoutExpired,UnicodeError):
            rows.append([name,str(p.relative_to(src)),sha,dup,0,0,0,0,0,'ошибка чтения']);continue
        matched=set()
        for j,s in enumerate(seq,1):
            for (prev,n),ratio in idx.matches(s):
                matched.add(j);overlaps.append([name,j,prev,n,ratio])
        if not dup:idx.add(name,seq)
        text=sum(bool(tokens(s)) for s in seq)
        substantive=sum(len(tokens(s))>=12 for s in seq)
        russian=sum(len(re.findall('[А-Яа-яЁё]',s))>=20 for s in seq)
        rows.append([name,str(p.relative_to(src)),sha,dup,len(seq),text,substantive,russian,len(matched),'резерв' if prefix=='reserve' else 'на проверку'])
    save(HERE/f'{prefix}.tsv',['id','файл','sha256','дубликат_файла','страниц','страниц_с_текстом','от_12_слов','от_20_кириллических_букв','похожие_страницы','статус'],rows)
    save(HERE/f'{prefix}-matches.tsv',['id','страница','совпадение_с','страница_источника','Jaccard'],overlaps)
    print(prefix,len(rows),'files, exact PDF repeats',sum(bool(r[3]) for r in rows),'totals', [sum(r[j] for r in rows) for j in range(4,9)],'read errors',sum(r[-1]=='ошибка чтения' for r in rows))
    print('matched against',Counter(x[2] for x in overlaps))
if __name__=='__main__':
    if len(sys.argv)>1:run(Path(sys.argv[1]).expanduser().resolve(),'reserve')
    else:run(HERE/'inbox','incoming')
