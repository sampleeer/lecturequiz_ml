import json, subprocess, sys, os
from engine import extract
from experiment import measure,save
from pathlib import Path

here = Path(__file__).resolve().parent
os.chdir(here)
root = Path(sys.argv[1]) if len(sys.argv)>1 else Path.home()/'Downloads/презентации CV'
topics = ['Основы обучения','Архитектуры сетей','Трансформеры','Рассуждения LLM','Классификация и детекция','Сегментация и видео','VAE и GAN','Диффузия и генерация','Текст и изображение','Качество и глубина','Перенос стиля']
files = [next((root/folder).glob(f'{n:02}_*.pdf')) for folder,count in [('николенко',4),('презы',7)] for n in range(1,count+1)]
pages = []
for f in files:
    raw = subprocess.check_output(['pdftotext',str(f),'-']).decode()
    pages.append([' '.join(t.split()) for t in raw.split('\f')[:-1]])
bank = []
for i,line in enumerate((here/'questions.txt').read_text().splitlines()):
    lecture = i//3 if i<12 else 4+(i-12)//2
    p,q,a,b,c,d,why = line.split('|')
    bank.append([lecture,int(p),q,[a,b,c,d],why,0])

# Generate gap-fill items only from passages with a known unambiguous span.
for line in (here/'terms.txt').read_text().splitlines():
    l,p,start,answer,b,c,d = line.split('|')
    l,p=int(l),int(p)
    passage=pages[l][p-1]
    pos=passage.index(start)
    end=passage.index(answer,pos)+len(answer)
    quote=passage[pos:end]
    assert quote.count(answer)==1 and len(quote)<240,quote
    bank.append([l,p,'Как заканчивается цитата? «'+quote[:-len(answer)]+'…»',[answer,b,c,d],quote,1])

save('corpus.json',pages)
measure(pages,bank)
auto=extract(pages)
save('candidates.json',auto)
reviewed=['Метод моментов (momentum)','VGG (Oxford','Так что если output gate','BERT: двунаправленный','GPT: причинная','У попыток с наградой','Attention U-Net (2018)','Для прогнозирования шума используется Vision','Качество сгенерированных изображений оценивают обычно','CycleGAN сохраняет цикл']
bank.extend(r for r in auto if any(r[4].startswith(s) for s in reviewed))
if Path('approved.json').exists():
    bank.extend(json.loads(Path('approved.json').read_text()))
for l,p,q,options,why,kind in bank:
    assert pages[l][p-1] and len(set(options))==4 and all(options)
assert len({r[2] for r in bank})==len(bank)
data=json.dumps([topics,[f.name for f in files],bank],ensure_ascii=False).replace('<','\\u003c')
(here/'quiz.html').write_text((here/'template.html').read_text().replace('/*DATA*/',data))
print(sum(map(len,pages)), 'pages,',len(bank),'questions')
