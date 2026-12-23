import nbformat as nb
from sources import *
data=load('study.json')
revision=load('models.json')['Qwen/Qwen3-8B']['revision']
book=nb.v4.new_notebook(metadata={'accelerator':'GPU','kernelspec':{'name':'python3','display_name':'Python 3','language':'python'}})
code=nb.v4.new_code_cell
book.cells=[nb.v4.new_markdown_cell('# LectureQuiz v5 · Qwen3 8B\nТолько генерация. 30 вопросов с заданными ответами и две независимые формулировки по каждому из 30 фрагментов без заданного ключа. Черновики сохраняются после каждого пакета.'),
    code('%pip -q install transformers==4.57.3 accelerate==1.10.1 bitsandbytes==0.48.2'),
    code(Path('prompts.py').read_text()+'\nrevision='+repr(revision)+'\ndata='+repr(data)),
    code(Path('cloud.py').read_text())]
for n,c in enumerate(book.cells):
    c.id='lecture-v5-'+str(n)
    if n>=2:compile(c.source,'cell','exec')
nb.validate(book);nb.write(book,'LectureQuiz_v5.ipynb')
