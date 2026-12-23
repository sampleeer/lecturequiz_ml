"""Build the offline student quiz and blind reviewing forms."""
import csv, json, random, argparse
from pathlib import Path
from rules import bank
from evaluate import PANEL,MODELS,study,summarize,paired

def save_html(filename,data):
    template=Path('app.html.in').read_text()
    encoded=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    Path(filename).write_text(template.replace('/*DATA*/',encoded))

def forms(rows,folder):
    for small in [False,True]:
        valid=[{k:r[k] for k in ('blind','slide','item','options')} for r in rows if r['item'] and (not small or r['slide']['id'] in PANEL)]
        if not valid:continue
        random.Random(42).shuffle(valid)
        save_html(folder/('panel.html' if small else 'review.html'),dict(mode='review',rows=valid))
    (folder/'metrics.json').write_text(json.dumps(summarize(rows),indent=2))

def inspect(rows):
    with open('audit.tsv') as f: entries=list(csv.DictReader(f,delimiter='\t'))
    notes={v['id']:v for v in entries}
    valid={r['key'] for r in rows if r['item']}
    assert len(notes)==len(entries) and set(notes)==valid,valid.symmetric_difference(notes)
    for r in rows:
        a=notes.get(r['key'])
        if a:
            assert a['reason'] and '0'<=a['ready']<=a['unique']<=a['key']<='1'
            r['note']=a
    return {col:summarize(rows,{r['blind']:r['note'][col]=='1' for r in rows if r['item']}) for col in ['key','unique','ready']}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--single')
    parser.add_argument('--out',type=Path,default=Path('.'))
    args=parser.parse_args()
    folder=args.out
    if args.single and folder.resolve()==Path('.').resolve():parser.error('Укажите отдельную папку --out')
    folder.mkdir(exist_ok=True,parents=True)
    rows=study({'S':args.single} if args.single else MODELS)
    forms(rows,folder)
    if args.single:return
    slides=json.loads(Path('slides.json').read_text())
    assert all([x['slide'] for x in rows if x['arm']==arm]==slides for arm in ['SA','SB','LA','LB'])
    audits=inspect(rows)
    (folder/'audit-summary.json').write_text(json.dumps(audits,indent=2))
    quizzes=[bank(slides,k) for k in range(42,54)]
    assert all(len(q)==10 for q in quizzes)
    (folder/'bank.json').write_text(json.dumps(quizzes[0],ensure_ascii=False,indent=2))
    save_html(folder/'index.html',dict(mode='demo',quizzes=quizzes,rows=rows,metrics=summarize(rows),audit=audits))

if __name__=='__main__':main()
