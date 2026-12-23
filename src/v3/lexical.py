"""Offline lecture retrieval and extractive item generation."""
import re
from collections import Counter
from math import log,sqrt

def tokens(text, mode):
    words=re.findall(r'[а-яёa-z0-9]{2,}',text.lower())
    if mode=='word':
        return Counter(words)
    return Counter(w[i:i+3] for word in words for w in [' '+word+' '] for i in range(len(w)-2))

class Search:
    def __init__(self, docs, mode='char'):
        self.mode=mode
        counts=[tokens(t,mode) for t in docs]
        df=Counter(k for vec in counts for k in vec)
        self.idf={k:1+log((len(docs)+1)/(v+1)) for k,v in df.items()}
        self.vec=[self.encode(c) for c in counts]

    def encode(self,c):
        weights={k:(1+log(v))*self.idf[k] for k,v in c.items() if k in self.idf}
        norm=sqrt(sum(v*v for v in weights.values())) or 1
        return {k:v/norm for k,v in weights.items()}

    def rank(self,query):
        q=self.encode(tokens(query,self.mode))
        scores=[sum(v.get(k,0)*w for k,w in q.items()) for v in self.vec]
        return sorted(range(len(scores)),key=scores.__getitem__,reverse=True)

groups=[
'Adam SGD RMSProp AdaGrad AdaDelta Momentum'.split(),
'ResNet VGG AlexNet Inception U-Net ViT LeNet DenseNet EfficientNet GoogLeNet'.split(),
'RNN LSTM GRU CNN Transformer MLP'.split(),
'ReLU GELU Sigmoid Softmax Tanh ELU'.split(),
'BERT GPT GPT-2 GPT-3 GPT-4 LLaMA T5'.split(),
'GRPO DPO PPO RLHF SFT RLVR'.split(),
'GAN VAE DDPM DDIM StyleGAN CycleGAN Pix2Pix BigGAN'.split(),
'CLIP BLIP StyleCLIP DreamBooth GLIDE DALL-E'.split(),
'FID PSNR SSIM LPIPS MSE RMSE IoU'.split(),
'SSD YOLO R-CNN Fast-RCNN RetinaNet'.split()]
def extract(pages):
    candidates=[]
    seen=set()
    for l,slides in enumerate(pages):
        for p,t in enumerate(slides,1):
            t=t.replace('Название данного слайда','')
            for s in re.split(r'[•●▪]|(?<=[.!?])\s+',t):
                s=s.strip(' .;')
                if not 44<=len(s)<=210 or len(re.findall('[а-яё]',s))<24: continue
                if re.search(r'слайда|http|\[|\]|//|𝑥|=|\d \d$|например|задани|баллов',s,re.I): continue
                for group in groups:
                    pat=r'(?<![\w-])('+'|'.join(map(re.escape,group))+r')(?![\w-])'
                    hits=re.findall(pat,s,re.I)
                    if len(hits)!=1: continue
                    a=hits[0]
                    q=re.sub(pat,'____',s,flags=re.I)
                    if a.lower() in q.lower() or q.lower() in seen: continue
                    seen.add(q.lower())
                    wrong=[w for w in group if w.lower()!=a.lower() and w.lower() not in q.lower()]
                    if len(wrong)<3: continue
                    candidates.append([l,p,'Какой термин пропущен? «'+q+'»',[a]+wrong[:3],s,2])
                    break
    return candidates
