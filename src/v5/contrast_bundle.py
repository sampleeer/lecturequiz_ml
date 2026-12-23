from pathlib import Path
import nbformat as nb
s=Path('second.py').read_text()
vote=s[s.index("solver_name="):s.index("with zipfile.ZipFile(")]
code=Path('contrast.py').read_text()+Path('extra.py').read_text()+vote+"""
with zipfile.ZipFile('lecture_v5_contrast.zip','w',zipfile.ZIP_DEFLATED) as z:
    z.write(p3)
    z.writestr('votes.json',json.dumps(votes))
    z.writestr('meta.json',json.dumps(dict(solver=solver_name,revision=solver_rev,device=torch.cuda.get_device_name())))
from google.colab import files
files.download('lecture_v5_contrast.zip')
"""
compile(code,'contrast_gpu.py','exec')
Path('contrast_gpu.py').write_text(code)
n=nb.read('LectureQuiz_v5_all.ipynb',as_version=4)
n.cells.extend([nb.v4.new_markdown_cell('### Дополнительный эксперимент\nПосле анализа первых 90 кандидатов меняем инструкцию 8B. Используем те же 30 страниц и тот же алгоритм проверки. Сохраните второй архив lecture_v5_contrast.zip.',id='note-v5-extra'),nb.v4.new_code_cell(code,id='run-v5-extra')])
nb.validate(n);nb.write(n,'LectureQuiz_v5_all.ipynb')
