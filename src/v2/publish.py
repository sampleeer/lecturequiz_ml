"""Rebuild the release from original PDFs or its portable, verified excerpt snapshot."""
import hashlib,json,subprocess,sys
from pathlib import Path
import os,base64

here=Path(__file__).resolve().parent
pdf_root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None
os.chdir(here)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def dump(value):return json.dumps(value,ensure_ascii=False,separators=(',',':'))
def write(path,text):Path(path).write_bytes(text.encode('utf8'))

titles=['Введение в глубокое обучение','Архитектуры сетей','Трансформеры','Рассуждения LLM','Классификация и детекция','Сегментация и видео','VAE и GAN','Диффузия и генерация','Текст и изображение','Качество и глубина','Перенос стиля']
keys=['n1','n2','n3','n4']+['e'+str(i) for i in range(1,8)]
pages={}
paths={}
if pdf_root:
    metadata={}
    for k,title in zip(keys,titles):
        n=int(k[1])
        folder='николенко' if k[0]=='n' else 'презы'
        file,=(pdf_root/folder).glob(f'{n:02}_*.pdf')
        paths[k]=file
        raw=subprocess.check_output(['pdftotext','-enc','UTF-8',str(file),'-']).decode()
        pages[k]=[' '.join(s.split()) for s in raw.split('\f')[:-1]]
        metadata[k]=dict(title=title,course='Николенко' if k[0]=='n' else 'Ефимова',number=n,
                         file=file.name,pages=len(pages[k]),sha256=sha(file.read_bytes()))
else:
    saved=json.loads(Path('sources.json').read_text())
    metadata=saved['lectures']
cards=[]
approved={'n1-60','e1-64','e1-105','e1-133','e1-137'}
drafts={r['id']:r for k in ('n1','e1') for r in json.loads(Path(k+'.json').read_text())}
for line in Path('cards.txt').read_text().splitlines():
    if line.startswith('# '):
        key=line[2:]
        continue
    page,topic,quote,question,*fields=line.split('|')
    code=f'{key}-{page}'
    card=dict(lecture=key,id=code,page=int(page),topic=topic,quote=quote)
    if pdf_root:
        if quote not in pages[key][int(page)-1]:raise ValueError((code,quote))
    elif saved['quotes'].get(code)!=quote:raise ValueError('Перепроверьте PDF '+code)
    if question.startswith('@'):card['calc']=question[1:]
    else:
        a,b,c,d,why=fields
        card.update(q=question,answers=[a,b,c,d],why=why)
        if code in approved:
            draft=drafts[code]
            if draft['original']!=question or draft['options']!=card['answers']:raise ValueError(code)
            card['alt']=draft['text']
        if code=='n2-90':card['origin']='Qwen · редактура'
    cards.append(card)
quotes={c['id']:c['quote'] for c in cards}
if len(quotes)!=len(cards):raise ValueError('duplicate ids')
snapshot=dump(dict(lectures=metadata,quotes=quotes))
if pdf_root:
    if Path('sources.json').exists() and Path('sources.json').read_text()!=snapshot:
        raise ValueError('Изменились PDF или цитаты. Проверьте новую версию отдельно.')
    write('sources.json',snapshot)
engine=Path('engine.js').read_text()
data=dict(lectures=metadata,cards=cards)
data['version']=sha((engine+dump(data)).encode())[:12]
write('bank.json',dump(data))
write('index.html',Path('view.html').read_text().replace('/*ENGINE*/',engine).replace('/*BANK*/',dump(data).replace('<','\\u003c')))
print(data['version'],len(cards),'cards',len(metadata),'PDF',sum('calc' in c for c in cards),'calculations')

if pdf_root:
    shots={}
    for c in cards:
        p=str(c['page'])
        image=subprocess.check_output(['pdftoppm','-f',p,'-l',p,'-singlefile','-scale-to','1300','-jpeg','-jpegopt','quality=83',str(paths[c['lecture']])])
        if not image.startswith(b'\xff\xd8'):raise ValueError(c['id'])
        shots[c['id']]='data:image/jpeg;base64,'+base64.b64encode(image).decode()
    write('slides-local.html',Path('index.html').read_text().replace('const slides={};','const slides='+dump(shots)+';'))
