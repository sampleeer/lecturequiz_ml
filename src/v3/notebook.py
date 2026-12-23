import json,nbformat as nb,inspect
from pathlib import Path
from prepare import task
md,code=nb.v4.new_markdown_cell,nb.v4.new_code_cell
n=nb.v4.new_notebook(metadata={'accelerator':'GPU','kernelspec':{'name':'python3','display_name':'Python 3','language':'python'},'colab':{'name':'LectureQuiz_v3.ipynb'}})
data='import json\n'+inspect.getsource(task)
for k in ['tasks','cards']:
    data+=k+'=json.loads('+repr(Path(k+'.json').read_text())+')\n'
n.cells=[md('# LectureQuiz v3 · QLoRA и поиск по лекции\nЗапуск в бесплатной среде GPU. Фрагменты и задания внутри. Не публикуйте материалы курса. Используется публичная модель Qwen 7B. Внешние API и Google Drive для вычислений не нужны.'),code('%pip -q install transformers==4.57.3 peft==0.17.1 accelerate==1.10.1 bitsandbytes==0.48.2'),md('## Данные\nОбучение на семи лекциях, валидация на n3 и e4, тест на n4 и e5. Разные варианты одного задания хранятся вместе.'),code(data+"print(len(cards),len(tasks))"),md('## Эксперимент\nФиксированные версии моделей, генерация с тремя способами выбора контекста. Нулевая эпоха участвует в выборе.'),code(Path('lab.py').read_text()),md('## Скачать адаптер, окружение, метрики и все ответы'),code("from google.colab import files\nfiles.download('lecture_v3.zip')")]
for c in n.cells:
    if c.cell_type=='code' and not c.source.startswith('%'):compile(c.source,'cell','exec')
nb.validate(n)
nb.write(n,'LectureQuiz_v3.ipynb')
