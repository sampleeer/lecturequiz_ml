"""Offline demo of the low-cost E2 variant. Does not read the pilot ratings."""
from rank import peers,canon,groups
import argparse
if __name__=='__main__':
    p=argparse.ArgumentParser(description='Подбор трёх терминов из той же категории')
    p.add_argument('answer',help='Ключ, например RoI Align')
    args=p.parse_args()
    key=canon(args.answer)
    pool=peers(args.answer)
    if len(pool)<3:p.exit(1,'В словаре недостаточно терминов для этого ключа. Нужна проверка преподавателя.\n')
    print('Категория —',groups[key])
    print('Ключ —',key)
    for i,c in enumerate(pool[:3],1):print(f'{i}. {c}')
    print('Проверьте все три варианта по условию вопроса.')
