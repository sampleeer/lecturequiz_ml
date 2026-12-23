"""Plan fixed inputs or run the parent pipeline with Gemma instead of Qwen2.5."""
from pathlib import Path
import argparse,os,json
from experiment import ROOT,SPEC
from inference import Engine,sha
from generate import read_pdf
from pipeline import run
from compare import build

def inputs(args):
    if not args.pdf:return json.loads(args.input.read_text())
    if not args.pages:raise ValueError('Укажите --pages')
    slides=[]
    for p in args.pages:
        try:slides.extend(read_pdf(args.pdf,[p]))
        except ValueError:slides.append(dict(id=f'pdf-{p}',page=p,topic=Path(args.pdf).stem,quote=''))
    return slides

def main():
    parser=argparse.ArgumentParser(description='Генерация Qwen3 с проверкой Gemma 3')
    parser.add_argument('--input',type=Path,default=ROOT.parent/'slides.json')
    parser.add_argument('--pdf',type=Path)
    parser.add_argument('--pages',nargs='+',type=int)
    parser.add_argument('--weights',type=Path,required=True)
    parser.add_argument('--author',type=Path,default=ROOT.parents[2]/'v5/weights')
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--baseline',type=Path)
    parser.add_argument('--replay',action='store_true')
    a=parser.parse_args()
    folder=a.out.resolve()
    if folder in {ROOT.parent/'run',ROOT/'results'}:parser.error('Выберите отдельную папку, чтобы сохранить оба исходных опыта.')
    source=inputs(a)
    engine=Engine(folder,a.author.resolve(),a.weights.resolve(),a.replay)
    if engine.info['judge']['model.safetensors']!=SPEC['files']['model.safetensors']['sha']:
        raise ValueError('Несовпадение весов Gemma 3')
    marker=folder/'input.sha256'
    value=sha(dict(slides=source,baseline=a.baseline.read_text() if a.baseline else None))
    if marker.exists() and marker.read_text().strip()!=value:parser.error('Отличаются входы, выберите новую папку.')
    marker.write_text(value+'\n')
    run(source,engine,a.baseline)
    os.chdir(ROOT.parent)
    build(folder)
    html=folder/'index.html'
    html.write_text(html.read_text().replace('<th>Qwen2.5</th>','<th>Gemma 3</th>'))
    print('Результаты:',html)
if __name__=='__main__':main()
