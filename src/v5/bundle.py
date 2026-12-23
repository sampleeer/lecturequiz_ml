from pathlib import Path
import nbformat as nb,json
s=Path('pipeline.py').read_text()
intro=s[s.index('def normalize'):s.index('def cloud_data')]+s[s.index('def solver_prompt'):s.index('def grade(')]
code=intro+Path('second.py').read_text()
compile(code,'gpu_only.py','exec')
Path('gpu_only.py').write_text(code)
n=nb.read('LectureQuiz_v5.ipynb',as_version=4)
n.cells[-1].source=n.cells[-1].source.replace("files.download('lecture_v5.zip')","print('8B complete')")
n.cells.append(nb.v4.new_code_cell(code,id='v5-compare'))
n.cells[0].source="""# LectureQuiz v5 · Сравнение генераторов
Включите GPU и выполните все ячейки. Ноутбук содержит только отобранные фрагменты, 30 готовых ключей с альтернативами и код. Новое обучение не выполняется.

1. Qwen3 8B генерирует вопросы с ключом и по две задачи с нуля на каждый фрагмент.
2. Qwen3 4B Instruct 2507 решает задачу с ключом и создаёт ещё по одному заданию.
3. Qwen2.5 1.5B решает вопросы в четырёх порядках вариантов, не видя ключа.
4. Сохраните lecture_v5_compare.zip для локальной проверки. Архив содержит сырые результаты обеих моделей, вероятности, версии пакетов и сведения об ускорителе.

Продолжение после ошибки возможно в той же среде. Ячейки читают сохранённые результаты по контрольным суммам. При смене материалов работайте в пустой среде."""
nb.validate(n);nb.write(n,'LectureQuiz_v5_all.ipynb')
