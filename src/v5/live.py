"""Fresh inference on Apple Silicon, or a computational replay of the saved Colab run."""
import os,subprocess,argparse,gc,shutil
from audit import rows,ROOT
from pipeline import *
from render import card,render
os.chdir(ROOT)

def parse_request(text):
    code="const api=require('./engine.js')(require('./previous.json'));console.log(JSON.stringify(api.parse(process.argv[1])))"
    config=json.loads(subprocess.check_output(['node','-e',code,'--',text],text=True))
    if config['lecture'] not in read('previous.json')['lectures'] or not 1<=config['count']<=50 or not 0<=config['seed']<=999999999:
        raise ValueError('Укажите существующую лекцию, 1–50 вопросов и номер варианта 0–999999999.')
    return config

def sources(lid):
    bypage={r['id']:r for r in read('study.json')['open'] if r['lecture']==lid}
    for r in read('pool.json'):
        if r['lecture']==lid and r['id'] not in bypage:
            # Add only whole bullets that can be traced to the page.
            r['quote']=' • '.join([r['quote']]+r['context'].split(' • ')[:-1])
            bypage[r['id']]=r
    return list(bypage.values())

def fresh(lecture,count,seed,folder,limit):
    from mac import gen,model4
    from solve import run
    if not Path('../model/model.safetensors').exists():raise RuntimeError('Для независимой проверки нужен ../model из v4')
    ctx=sources(lecture)
    random.Random(seed).shuffle(ctx)
    ctx=ctx[:limit or (count*2)]
    jobs=[(r,k,open_prompt(r,k)) for r in ctx for k in (0,1,2)]
    sign=sha([jobs,read('models.json'),Path('mac.py').read_text(),Path('pipeline.py').read_text(),Path('solve.py').read_text()])
    path=folder/'raw.json'
    orig=read(path) if path.exists() else dict(signature=sign,raw={})
    if orig['signature']!=sign:raise RuntimeError('Контекст изменился. Для нового прогона выберите другую папку.')
    built=[]
    model=tok=None
    for i,(r,k,prompt) in enumerate(jobs,1):
        uid=r['id']+'/'+str(k)
        if uid not in orig['raw']:
            if model is None:model,tok=model4()
            if shutil.disk_usage(ROOT).free<4*1024**3:raise RuntimeError('Мало места. Генерация приостановлена, тексты сохранены.')
            orig['raw'][uid]=gen(model,tok,prompt,285)
            tmp=path.with_suffix('.tmp')
            dump(tmp,orig);tmp.replace(path)
        built.append(item(r,'q4-'+str(k),orig['raw'][uid]))
        print('MLX',i,len(jobs),uid,flush=True)
    del model,tok
    gc.collect()
    import mlx.core as mx
    mx.clear_cache()
    votes=run(built,folder/'local-votes.json')
    for r in built:r.update(grade(r,votes.get(r['uid'])))
    return built

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('request')
    parser.add_argument('--mlx',action='store_true',help='запустить локальную генерацию с нуля')
    parser.add_argument('--pages',type=int,help='ограничить количество страниц для MLX')
    parser.add_argument('--out',type=Path)
    parser.add_argument('--gpu-zip',type=Path,help='новый lecture_v5_compare.zip с теми же входами')
    opt=parser.parse_args()
    if opt.mlx and opt.gpu_zip:parser.error('Выберите один режим инференса.')
    cfg=parse_request(opt.request)
    lid,n,seed=cfg['lecture'],cfg['count'],cfg['seed']
    if opt.pages is not None and (not opt.mlx or opt.pages<=0):parser.error('--pages задают только для MLX, целым числом больше нуля')
    mode='mlx' if opt.mlx else ('colab' if opt.gpu_zip else 'replay')
    folder=opt.out or Path('runs')/f'{mode}-{lid}-{n}-{seed}'
    if folder.resolve()==ROOT:parser.error('Выберите отдельную папку запуска.')
    folder.mkdir(exist_ok=True,parents=True)
    if not opt.mlx and lid not in {r['lecture'] for r in read('study.json')['open']}:
        parser.error('Сохранённые прогоны есть только для n1, n3, e1. Для остальных лекций используйте --mlx.')
    marker=folder/'request.json'
    run=dict(mode=mode,config=cfg,pages=opt.pages)
    if opt.gpu_zip:run['zip_sha256']=hashlib.sha256(opt.gpu_zip.read_bytes()).hexdigest()
    if (marker.exists() and read(marker)!=run) or (not marker.exists() and any(folder.iterdir())):parser.error('Выберите другую папку, эта уже содержит другие данные.')
    dump(marker,run)
    results=fresh(lid,n,seed,folder,opt.pages) if opt.mlx else [r for r in rows(opt.gpu_zip) if r['open'] and r['lecture']==lid]
    wins=best(results)
    dump(folder/'audit.json',dict(attempts=results,selected=[x['uid'] for x in wins],requested=n,available=len(wins)))
    print('Режим',mode,'· запрос',n,'· автоматический отбор',len(wins),'из',len({r['id'] for r in results}),'страниц')
    if not wins:raise SystemExit('Нет принятых заданий. См. audit.json')
    size=min(n,len(wins))
    note=('Новая генерация на Mac.' if opt.mlx else 'Повтор отбора из сохранённых ответов Colab.')+' Только автоматическая проверка. В ключах возможны ошибки.'
    if size<n:note+=f' Доступно {size} из {n} запрошенных.'
    b=render([card(r) for r in wins],folder,note)
    code='-'.join(map(str,[lid,size,seed,b['version']]))
    summary=subprocess.check_output(['node','quiz.js',code],cwd=folder)
    (folder/'quiz.json').write_bytes(summary)
    index=folder/'index.html'
    index.write_text(index.read_text().replace('course();counts(10);',f"course();apply('{code}');"))
    print(code, index.resolve())
if __name__=='__main__':main()
