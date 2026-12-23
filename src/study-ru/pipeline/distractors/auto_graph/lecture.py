"""Create a fresh graph for a PDF, or a JSON list of pages, without a question bank."""
import argparse,subprocess
from extract import clean,read,write,windows,prompt,ROOT,Engine
from graph_auto import build,lookup
from pathlib import Path
def load_file(src):
    if src.suffix.casefold()=='.pdf':
        pages=subprocess.check_output(['pdftotext','-enc','UTF-8',str(src.resolve()),'-']).decode().split('\f')
        if pages and not pages[-1].strip():pages.pop()
    else:pages=read(src)
    if not isinstance(pages,list) or not all(isinstance(s,str) for s in pages):raise ValueError('Нужен JSON-массив текстов страниц')
    if not any(t.strip() for t in pages):raise ValueError('Нет текстового слоя. Нужен OCR.')
    return {'doc':[clean(t)[:139] for t in pages]}
def main():
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path)
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--answer')
    p.add_argument('--llm',action='store_true')
    p.add_argument('--author',type=Path,default=ROOT/'v5/weights')
    p.add_argument('--judge',type=Path,default=ROOT/'model')
    opt=p.parse_args()
    pages=load_file(opt.source)
    opt.out.mkdir(exist_ok=True,parents=True)
    file=opt.out/'pages.json'
    if file.exists() and read(file)!=pages:p.error('В папке уже есть другой текст. Укажите новую папку.')
    write(file,pages)
    raw={}
    if opt.llm:
        model=Engine(opt.out,opt.author,opt.judge,False)
        for k,chunk in windows(pages):
            if any(chunk.values()):raw.update(model.run('taxonomy',{k:prompt(chunk)},limit=175))
        write(opt.out/'taxonomy.json',raw)
    graph=build(pages,raw)
    write(opt.out/('graph.json' if opt.llm else 'rules.json'),graph)
    print('Страниц',len(pages['doc']),'без текста',pages['doc'].count(''),'терминов',len(graph['nodes']))
    if opt.answer:
        hits=lookup(graph,'doc',opt.answer)
        for v in hits[:3]:print(v['text'],v['via'][0]['target'])
        if len(hits)<3:print('Недостаточно соседей для полной тройки.')
        print('Проверьте варианты по формулировке вопроса.')
if __name__=='__main__':main()
