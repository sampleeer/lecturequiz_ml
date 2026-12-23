"""Conservative templates for known lecture fragments. Numeric parameters are new conditions."""
from random import Random
import re, unicodedata, json
from pathlib import Path

def build(slide,seed=42):
    text=unicodedata.normalize('NFKC',slide['quote'])
    t=' '.join(text.split())
    rng=Random(seed)
    def item(q,a,w,why):
        values=list(map(str,[a,*w]))
        assert len(values)==len(set(values))==4
        return dict(q=q,answer=values[0],wrong=values[1:],why=why)
    # Check the branches, not just the name of the activation.
    z=re.sub(r'\s+','',t)
    n=rng.randint(2,9)
    if 'ReLU(x)={0,ifx<0,x,ifx≥0' in z:
        return item(f'На вход ReLU поступили числа −{n} и {n}. Какова сумма двух выходов?',n,
            [0,2*n,-n],f'Для отрицательного входа получаем 0, для положительного {n}. Их сумма равна {n}.')
    if 'LReLU(x)={ax,ifx<0,x,ifx>0' in z:
        return item(f'Чему равна Leaky ReLU при входе −{n*10} и коэффициенте отрицательной ветви a = 0,1?',-n,
            [0,n,-10*n],f'Вход меньше нуля. Умножаем его на коэффициент отрицательной ветви и получаем −{n}.')
    if 'Линейная комбинация входов, потом нелинейность' in t and 'h(w' in t:
        return item(f'У перцептрона веса (2, −1), вход ({n}, 1), смещение равно нулю. Какое число поступит на вход функции активации?',
            2*n-1,[2*n+1,2*n,n-1],f'Сначала вычисляем скалярное произведение весов и входа. Получаем 2 × {n} − 1 = {2*n-1}.')
    if 'после каждого примера' in t and 'мини-батчи' in t and 'стохастический градиентный спуск' in t:
        return item(f'Размер выборки равен {n*12}. Сколько обновлений параметров выполнит SGD за одну эпоху, если обрабатывает по одному примеру без повторов?',
            n*12,[1,n*6,n*12-1],'Каждому примеру соответствует одно обновление. За эпоху каждый пример встречается один раз.')
    if 'ut=γut−1+η' in z and 'x=x−ut' in z:
        return item(f'В методе Momentum предыдущая скорость равна {2*n}, коэффициент инерции равен 0,5. Текущий градиент равен нулю. Чему равна новая скорость?',
            n,[0,2*n,-n],f'Вклад градиента равен нулю. От прошлой скорости остаётся 0,5 × {2*n} = {n}.')
    if 'слояlпередаетсянаслойl+2' in z and 'skip connection' in t:
        return item(f'В остаточном блоке ResNet соединение пропускает один промежуточный слой. На какой слой оно передаст выход слоя {n}?',
            n+2,[n+1,n+3,n-1],f'В этой схеме переход идёт от слоя l к слою l + 2. Получаем {n} + 2 = {n+2}.')
    if 'Свернем каждый канал сверткой 3х3' in t and 'сконкатенированный тензор сверткой 1х1' in t:
        return item('В блоке MobileNet каждый канал уже обработали отдельным ядром 3 × 3. Какую свёртку применяют к объединённому тензору в этой схеме?',
            '1 × 1',['3 × 3','1 × 3','3 × 1'],'Пространственная обработка по каналам завершена. Для их смешивания используют точечную свёртку 1 × 1.')
    match=re.search(r'Одностадийные \(One-Stage\) [–—-] (.+?) • Двустадийные \(Two-Stage\) [–—-] ([A-Za-z, -]+)',t)
    if match:
        groups=[list(map(str.strip,g.strip().split(','))) for g in match.groups()]
        if all(len(set(g))>=3 and all(g) for g in groups) and not set(groups[0])&set(groups[1]):
            side=1  # Avoid three R-CNN names as the only distractors.
            a=rng.choice(groups[side])
            w=rng.sample(groups[1-side],3)
            label=['одностадийным','двустадийным'][side]
            other=['двустадийных','одностадийных'][side]
            return item(f'Какой из этих детекторов относится к {label}?',a,w,
                        f'{a} входит в группу {label[:-2]}ых детекторов. Все три альтернативы входят в группу {other}.')
    if '−∞ для будущих токенов' in t and 'нулевыми' in t:
        return item('В авторегрессионном декодере есть доступные позиции. Какой вес после softmax получит будущая позиция, если её логит заменили на −∞?',
            '0',['1','−∞','0,5'],'Экспонента от −∞ равна нулю. После нормировки вес остаётся нулевым. Сам логит и вес внимания различаются.')
    if '2⋅32⋅32⋅128' in z and '32головы' in z and '32слоя' in z:
        value=2*32*32*128*n
        return item(f'У модели 32 слоя, в каждом 32 головы. Для каждой головы и каждого токена хранят ключ и значение по 128 чисел. Сколько чисел в KV-кэше при длине последовательности {n}?',
            value,[value//2,value//32,value*2],
            f'Два вектора на голову дают 2 × 32 × 32 × 128 × {n} = {value} чисел. Размер в байтах здесь не нужен.')
    return None

def bank(rows,seed=42):
    return [dict(slide=s,item=x) for i,s in enumerate(rows) if (x:=build(s,seed+i))]

if __name__=='__main__':
    import argparse
    from generate import read_pdf
    p=argparse.ArgumentParser()
    p.add_argument('--seed',type=int,default=42)
    p.add_argument('--pdf')
    p.add_argument('--pages',nargs='+',type=int)
    args=p.parse_args()
    if args.pdf and not args.pages:p.error('Для PDF укажите --pages')
    rows=list(read_pdf(args.pdf,args.pages)) if args.pdf else json.loads(Path('slides.json').read_text())
    print(json.dumps(bank(rows,args.seed),ensure_ascii=False,indent=2))
