"""Build an optional student-only rerun with frozen questions."""
from pathlib import Path
import nbformat as nb,json,hashlib
from validate import inputs,verify
data=inputs()
run=verify(data)
train=json.loads(Path('extended.json').read_text())
valid=run['valid']
assert len(train)==500 and len({r['id'] for r in train})==len(train)
idx={r['id']:r for r in data['train']}
for row in train:
    base=idx[row['id']]
    assert base['quote']==row['quote'] and base['answer']==row['options'][row['correct']]
n=nb.read('LectureQuiz_v4.ipynb',as_version=4)
n.cells[0].source='# LectureQuiz · 500 примеров\nДополнительный эксперимент. Вопросы учителя зафиксированы, 22 примера отредактированы после первого запуска. Тестовые примеры уже анализировались. Это повторная проверка, для подтверждения результата понадобятся новые лекции.'
n.cells[4].source='## Загрузка зафиксированных вопросов без вызова учителя'
src=Path('experiment.py').read_text().split('def teach():')[0]
src=src.replace("Path('lecture_v4')","Path('lecture_500')")
src+='\ntrain='+repr(train)+'\nvalid='+repr(valid)+"""
write('train.json',train)
write('valid.json',valid)
meta['training_sha256']=digest(train)
write('meta.json',meta)
print(len(train),len(valid))"""
n.cells[5].source=src
n.cells[6].source='## QLoRA и повторная оценка'
n.cells[7].source=Path('fit.py').read_text().replace("make_archive('lecture_v4'","make_archive('lecture_500'")
n.cells[8].source="from google.colab import files\nfiles.download('lecture_500.zip')"
for c in n.cells:
    if c.cell_type=='code' and not c.source.startswith('%'):compile(c.source,'cell','exec')
nb.validate(n)
nb.write(n,'LectureQuiz_500.ipynb')
