from extract import read,R,D
from view_auto import METHODS
out=[]
for k,v in read(R/'summary.json').items():
    out+=['## '+('Исходные 12 вопросов' if k=='pilot' else 'Дополнительные 8 вопросов'),'',
          '| Метод | Заполнено мест | Собрано троек | Правдоподобные | Удачные тройки | Вопросы с риском |',
          '|---|---:|---:|---:|---:|---:|']
    for m,t in v.items():
        n=t['n']
        out.append(f'| {m} · {METHODS[m]} | {t["slots"]}/{n*3} | {t["complete"]}/{n} | {t["P"]}/{n*3} | {t["full"]}/{n} | {t["risk"]}/{n} |')
    out.append('')
(D/'README.md').write_text((D/'findings.md').read_text()+'\n'+'\n'.join(out)+'\n'+(D/'methods.md').read_text())
