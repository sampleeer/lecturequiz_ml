"""Verify text fragments against local slide PDFs and count MuSeRC records."""
import json,re,sys,zipfile,unicodedata
from pathlib import Path
from generate import digest,read_pdf

def norm(s):
    return re.sub(r'\s+','',unicodedata.normalize('NFKC',s)).lower()
def compare(root):
    slides=json.loads(Path('slides.json').read_text())
    for k,data in json.loads(Path('sources.json').read_text())['lectures'].items():
        p=next(Path(root).rglob(data['file']))
        assert digest(p)==data['sha256']
        items=[x for x in slides if x['lecture']==k]
        for s,t in zip(items,read_pdf(p,[x['page'] for x in items])):
            text=norm(t['quote'])
            if norm(s['quote']) not in text:
                parts=norm(s['quote']).split('•')
                for part in parts:
                    assert part in text, (s['id'],part)
                    text=text.partition(part)[2]
                print('Выборочные тезисы:',s['id'])
        print(k,len(items),data['sha256'])
if __name__=='__main__':compare(sys.argv[1])

def count_muserc(path):
    meta=json.loads(Path('muserc.json').read_text())
    assert digest(Path(path))==meta['sha256']
    with zipfile.ZipFile(path) as z:
        for split in ['train','val','test']:
            rows=list(map(json.loads,z.read('MuSeRC/'+split+'.jsonl').splitlines()))
            pairs=[(r['idx'],q) for r in rows for q in r['passage']['questions']]
            print(split,len(rows),len(pairs))
            if split=='val':
                match=[[i,q['idx']] for i,q in pairs if len(q['answers'])==4 and sum(a['label'] for a in q['answers'])==1]
                assert match==meta['passage_question_ids']
                print('4/1',len(match),len(set(i for i,_ in match)))
if __name__=='__main__' and len(sys.argv)>2:count_muserc(sys.argv[2])
