"""Generate draft test items with a local MLX model. No network calls."""
import argparse,json,re,time
from pathlib import Path
from engine import Search
from experiment import save

tasks=[
(1,'адаптивные методы градиентного спуска модификация Adagrad','Adam','SGD','RMSProp','AdaGrad'),
(2,'остаточное обучение разности','ResNet','AlexNet','VGG','Inception'),
(3,'рекуррентные сети состояние ячейки','LSTM','CNN','Transformer','MLP'),
(4,'двунаправленный энкодер маскированных токенов','BERT','GPT','GPT-2','GPT-3'),
(4,'группа ответов награды','GRPO','DPO','SFT','PPO'),
(5,'детектор Single Shot Multibox','SSD','YOLO','R-CNN','RetinaNet'),
(6,'объёмная сегментация MRI CT','3D U-Net','AlexNet','ViT','ResNet'),
(8,'дообучение конкретный визуальный объект','DreamBooth','GLIDE','CLIP','BLIP'),
(9,'текстовые описания изображений visual question answering','BLIP','StyleCLIP','GLIDE','DreamBooth'),
(11,'сохраняет цикл учитывая качество преобразования изображений','CycleGAN','StyleGAN','BigGAN','DDPM')]
def draft(model,tok,task,rag):
    from mlx_lm import generate
    l,topic,a,*wrong=task
    pages=corpus[l-1]
    ids=[i for i,t in enumerate(pages) if re.search(r'(?<!\w)'+re.escape(a)+r'(?!\w)',t,re.I)]
    if not ids: raise ValueError('Термин отсутствует в тексте PDF: '+a)
    i=ids[Search([pages[k] for k in ids]).rank(topic)[0]]
    source=pages[i][:1250]
    prompt=('Составь один короткий вопрос на русском языке для теста по машинному обучению. '
        'Ответ должен быть «'+a+'». Не упоминай ответ в вопросе. Спроси о характерном свойстве метода. '
        'Напиши только вопрос, без вариантов ответа и комментариев. Тема — '+topic+'.')
    if rag: prompt+=' Используй только этот фрагмент лекции:\n'+source
    if rag and args.mask:
        masked=re.sub(re.escape(a),'[X]',source,flags=re.I)
        prompt=('Преврати описание [X] в один вопрос на русском языке. Начни с «Какой метод» или «Какая архитектура». '
            'Пример текста: [X] предсказывает следующий токен. Пример вопроса: Какая модель предсказывает следующий токен? '
            'Не пиши [X] и ответ. Верни одну строку со знаком вопроса. Текст: '+masked+'\nВопрос:')
    message=tok.apply_chat_template([dict(role='user',content=prompt)],tokenize=False,add_generation_prompt=True)
    t=time.perf_counter()
    raw=generate(model,tok,prompt=message,max_tokens=85,verbose=False)
    q=re.sub('^Вопрос: *','',raw.strip(),flags=re.I)
    reasons=[]
    if not (20<=len(q)<=220 and q.endswith('?') and q.count('?')==1): reasons.append('format')
    if '[X]' in q or any(v.casefold() in q.casefold() for v in [a,*wrong]): reasons.append('leak')
    if len(re.findall('[а-яё]',q,re.I))<15: reasons.append('language')
    if len(set(v.casefold() for v in [a,*wrong]))!=4: reasons.append('duplicate')
    return dict(method='rag' if rag else 'base',seconds=round(time.perf_counter()-t,2),
                question=q,options=[a,*wrong],lecture=l,page=i+1,source=source,errors=reasons)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--task',nargs=6,metavar=('LECTURE','TOPIC','KEY','B','C','D'))
    parser.add_argument('--mask',action='store_true')
    args=parser.parse_args()
    from mlx_lm import load
    corpus=json.loads(Path('corpus.json').read_text())
    model,tok=load('./model')
    output=[]
    if args.task: tasks=[(int(args.task[0]),*args.task[1:])]
    for task in tasks:
        for rag in ([True] if args.task or args.mask else [False,True]):
            row=draft(model,tok,task,rag)
            print(row['method'],task[2],row['question'],row['errors'],flush=True)
            output.append(row)
            save('draft.json' if args.task else ('masked.json' if args.mask else 'runs.json'),output)
