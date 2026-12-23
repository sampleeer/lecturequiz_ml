import json,nbformat as nb
from pathlib import Path
corpus=json.loads(Path('corpus.json').read_text())
rows=[]
for i,line in enumerate(Path('questions.txt').read_text().splitlines()):
    l=i//3 if i<12 else 4+(i-12)//2
    p,q,*choices,why=line.split('|')
    if i in (2,15,18):continue
    rows.append(dict(lecture=l+1,page=int(p),context=corpus[l][int(p)-1][:680],question=q,options=choices))
data='rows='+repr(rows)+'''
train=[r for r in rows if r['lecture'] not in (3,4,6,9)]
valid=[r for r in rows if r['lecture'] in (3,6)]
test=[r for r in rows if r['lecture'] in (4,9)]
assert len(train)+len(valid)+len(test)==len(rows)
print('Обучение, валидация, тест',len(train),len(valid),len(test))'''
exec(data)
n=nb.v4.new_notebook(metadata={'accelerator':'GPU','kernelspec':{'name':'python3','display_name':'Python 3','language':'python'},'colab':{'name':'LectureQuiz.ipynb'}})
md,code=nb.v4.new_markdown_cell,nb.v4.new_code_cell
n.cells=[md('# Генерация вопросов по слайдам · LoRA\nПилот на двух курсах ИТМО. Выберите бесплатный GPU и выполните все ячейки. Данные уже внутри. Drive и API-ключи не нужны. Не публикуйте ноутбук вместе с фрагментами лекций.'),code('%pip -q install transformers==4.57.3 peft==0.17.1 accelerate==1.10.1'),md('## Выборки по лекциям\nОтложены лекции про трансформеры и сегментацию для валидации, LLM и text-to-image для теста. Исключены три задания с придуманными числами. Задача модели — сформулировать вопрос по фрагменту и ключу.'),code(data),md('## Обучение и сравнение\nЗамороженные веса Qwen, адаптеры Q и V, три эпохи. Нулевая эпоха участвует в выборе. Ошибка считается только на токенах вопроса и маркере конца. Сравните смысл вопросов вручную, снижение ошибки не гарантирует корректности.'),code(Path('train.py').read_text()),md('## Результаты\nАрхив содержит адаптер, токенизатор и результаты. Сохраните его до отключения среды.'),code('from google.colab import files\nfiles.download("quiz_result.zip")')]
nb.validate(n)
for c in n.cells:
    if c.cell_type=='code' and not c.source.startswith('%'):compile(c.source,'cell','exec')
nb.write(n,'LectureQuiz.ipynb')
