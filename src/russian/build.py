"""Generate two self-contained Russian notebooks with unchanged v6.1 model calls."""
import hashlib
import json
from pathlib import Path
import re
import nbformat

ROOT = Path(__file__).resolve().parent

def load(file):
    return json.loads((ROOT / file).read_text(encoding="utf-8"))

def generate():
    src = nbformat.read(ROOT / "SciQ30_v61.ipynb", 4)
    code, sep, payload = src.cells[2].source.rpartition("\nslides=")
    english = load("sciq-en.json")
    import ast
    assert sep and ast.literal_eval(payload) == english
    lines = (ROOT / "sciq-ru.txt").read_text(encoding="utf-8").splitlines()
    ru = []
    assert len(english) == len(lines) == 30
    for original, line in zip(english, lines):
        idx, quote = line.split(" ",1)
        assert original["id"] == "sciq-val-"+idx and len(quote) > 60
        ru.append({**original, "quote":quote})
    assert [r["id"] for r in ru] == load("sciq-manifest.json")["ids"]
    (ROOT/"sciq-ru.json").write_text(json.dumps(ru,ensure_ascii=False,indent=2)+"\n", encoding="utf-8")
    assert hashlib.sha256((ROOT/"sberquad30.json").read_bytes()).hexdigest() == load("manifest.json")["sample_sha256"]
    specs = [
        ("SberQuAD30_v61.ipynb","sberquad30v61",load("sberquad30.json"),
         "SberQuAD · 30 исходных русских текстов",
         "Тематическая подвыборка validation. В ноутбук включены только тексты и названия тематических групп. Исходные вопросы и ключи оставлены за пределами эксперимента."),
        ("SciQ30_RU_v61.ipynb","sciq30ru61",ru,
         "SciQ · 30 фрагментов в русском переводе",
         "Неофициальный перевод полей support из тех же 30 примеров validation. Оригинал — [AllenAI SciQ](https://huggingface.co/datasets/allenai/sciq), Welbl, Liu & Gardner (2017), [CC BY-NC 3.0](https://creativecommons.org/licenses/by-nc/3.0/). Только для некоммерческого использования."),
    ]
    for file,tag,items,title,note in specs:
        assert len({r["id"] for r in items})==len({r["quote"] for r in items})==len(items)==30
        assert all(set(r)=={"id","topic","quote"} and re.search("[а-яА-Я]",r["quote"]) for r in items)
        nb = nbformat.from_dict(json.loads(nbformat.writes(src)))
        nb.cells[0].source = (f"# {title} · v6.1\n{note}\n\n"
            f"Запустите все ячейки в чистой среде Colab с GPU. В конце скачается `{tag}.zip`. "
            "Основное сравнение — E1 и E4 на одних и тех же фрагментах. "
            "E1–E4 показывают прохождение формата. E5 и E6 служат для диагностики. "
            "Содержательную пригодность оценивают отдельно, включая пропуски в знаменатель.")
        nb.cells[2].source = code+sep+repr(items)
        nb.cells[3].source = src.cells[3].source.replace("sciq30v61",tag)
        nbformat.validate(nb)
        compile(nb.cells[2].source,file,"exec")
        compile(nb.cells[3].source,file,"exec")
        nbformat.write(nb, ROOT/file)

if __name__=="__main__":
    generate()
