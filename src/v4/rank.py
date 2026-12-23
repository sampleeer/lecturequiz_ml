"""E5 encoder and hard negatives. No access to external test data."""
import os,random,json,re,hashlib
from pathlib import Path
import torch
from torch.nn.functional import normalize
from transformers import AutoModel,AutoTokenizer
os.environ['HF_HUB_OFFLINE']='1'
torch.set_num_threads(2)
torch.manual_seed(42)
directory='../v3/e5' if Path('../v3/e5').exists() else 'e5'
model=AutoModel.from_pretrained(directory,local_files_only=True).eval()
tok=AutoTokenizer.from_pretrained(directory,local_files_only=True)
@torch.no_grad()
def embed(rows,kind='passage'):
    chunks=[]
    for i in range(0,len(rows),20):
        x=tok([kind+': '+s for s in rows[i:i+20]],padding=True,truncation=True,max_length=256,return_tensors='pt')
        h=model(**x).last_hidden_state
        chunks.append(normalize((h*x.attention_mask[:,:,None]).sum(1),dim=1))
    return torch.cat(chunks)
def main():
    a=json.loads(Path('pool.json').read_text())
    a=[c for c in a if not re.search(r'(?:\b[A-Z][a-z]+ [A-Z]\.|[a-z] et al|\b[\w-]+@|\b(?:проект|объявлени|семинар|фамили|экзамен|зач[её]т)\w*|[А-Я][а-я]+ [А-Я]\.)',c['quote']) and not re.search(r'\b(Chang|Image|Model|Style|Deep|TransformerS|Figure|Training|Large|Results|Paper|Segmentation|Layer|Baseline|Auto|Text|Open|Real|Methods|Multi|Vision|Pre|Networks|Network|Conditional|Score|Generative|Diffusion|Computer|Loss|Object|Visual|Average|Batch|Classification|Detection|Convolutional|Dataset|Deep|Language|Learning|Table)\b',c['answer'])]
    v=embed([c['quote'] for c in a]);terms=embed([c['answer'] for c in a])
    scores=.7*(v@v.T)+.3*(terms@terms.T)
    rows=[]
    for i,c in enumerate(a):
        wrong=[];lemmas={c['lemma']}
        for j in scores[i].argsort(descending=True).tolist():
            other=a[j]; w=other['answer']
            if other['lecture']=='e6' or other['group']!=c['group'] or other['lemma'] in lemmas:continue
            if w.lower() in c['quote'].lower() or c['answer'].lower() in w.lower():continue
            if c['group']=='en' and (w.lower().startswith(c['answer'].lower()[:4]) or len(w)>20):continue
            wrong.append(w if c['group']=='en' else w.lower());lemmas.add(other['lemma'])
            if len(wrong)==3:break
        if len(wrong)!=3:continue
        c['wrong']=wrong
        c['topic']=dict(n1='Основы нейросетей',n2='Архитектуры сетей',n3='Трансформеры',n4='Языковые модели',e1='Классификация и детекция',e2='Сегментация и видео',e3='GAN и VAE',e4='Диффузионные модели',e5='Генерация изображений по тексту',e6='Качество изображений и глубина',e7='Перенос стиля')[c['lecture']]
        rows.append(c)
    print('candidates',len(rows))
    Path('ranked.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
