from pathlib import Path
import nbformat as nb,json
data=json.loads(Path('input.json').read_text())
data['test']=json.loads(Path('holdout.json').read_text())
n=nb.v4.new_notebook(metadata={'accelerator':'GPU','kernelspec':{'name':'python3','display_name':'Python 3','language':'python'},'colab':{'name':'LectureQuiz_v4.ipynb'}})
md,code=nb.v4.new_markdown_cell,nb.v4.new_code_cell
n.cells=[md('# LectureQuiz v4 · Qwen 7B → 1.5B\nGPU. Материалы встроены. Не публикуйте без разрешения. Полные PDF не используются. Сначала учитель генерирует вопросы, затем обучается адаптер ученика. Учитель не видит тестовые задания.'),code('%pip -q install transformers==4.57.3 peft==0.17.1 accelerate==1.10.1 bitsandbytes==0.48.2'),md('## Данные и контроль качества'),code(Path('common.py').read_text()+'\ndata='+repr(data)+'\nprint({k:len(v) for k,v in data.items()})'),md('## Генерация учителем и отсев. Промежуточный архив teacher_v4.zip'),code(Path('experiment.py').read_text()),md('## QLoRA и проверка на двух новых лекциях'),code(Path('fit.py').read_text()),code("from google.colab import files\nfiles.download('lecture_v4.zip')")]
for c in n.cells:
    if c.cell_type=='code' and not c.source.startswith('%'):compile(c.source,'cell','exec')
nb.validate(n);nb.write(n,'LectureQuiz_v4.ipynb')
from common import package
for r in sum(data.values(),[]):package(r,'?','test')
