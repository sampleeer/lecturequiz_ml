"""Reproduce the sample from a pinned, public validation file. No model calls."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile
import urllib.request
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
SBER = (
    "https://huggingface.co/datasets/kuznetsoffandrey/sberquad/resolve/"
    "deb870ee29b280657470f2c3851e9b23899fdbc3/sberquad/validation-00000-of-00001.parquet",
    "6a2617d1212cb32e26e5a19f95a3e36a9c89fca8e60f6bcc9fe363ea78610d6f",
)
MU = (
    "https://huggingface.co/datasets/RussianNLP/russian_super_glue/resolve/"
    "53cb9d7f38b34c308a2eea3f4797f9edc7947d8b/data/MuSeRC.zip",
    "679d69df99113d8ca6416eda5583a81ab324f5438097216a416d09e745d2f668",
)
GROUPS = {
    "Изображения, фотография и кино": (
        r"\b(?:пиксел|светочувствительн|голограф|кинопл[её]н|кинокамер|фотоаппарат|формат.{1,2} кадра|"
        r"цифров.{1,4} изображени|кинопроектор|компьютерн.{1,4} график|ч[её]ткости|разрешени.{1,2} экран|фотографи[яию]|сенсибилизац)"
    ),
    "Математика и теория вероятностей": (
        r"\b(?:теори[ияю] вероятност|вероятностн[а-я]+ мер|случайн[а-я]+ величин|распределени[ея] величин|"
        r"математическ[а-я]+ ожидани|дисперси|дифференциальн.{1,4} уравнени|векторн.{1,4} пространств|аксиом.{1,4} геометри|"
        r"теорем|геометри[ияю]\b|математическ.{1,3} статистик|метод.{1,2} наименьших квадратов)"
    ),
    "Информатика и вычислительная техника": (
        r"\b(?:информатик|машинн.{1,4} обучени|обработк.{1,4} данн|компьютерн.{1,4} наук|процессор|вычислительн|"
        r"программирова|программно.{1,3} обеспечени|операционн.{1,3} систем)"
    ),
}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def write(name, data):
    (ROOT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")

def source(local, spec, temp):
    url, expected = spec
    path = Path(local) if local else Path(temp) / url.split("/")[-1]
    if not local:
        urllib.request.urlretrieve(url, path)
    if sha(path.read_bytes()) != expected:
        raise ValueError(f"Unexpected SHA-256 for {path}")
    return path

def muserc(path):
    with ZipFile(path) as z:
        data = list(map(json.loads, z.read("MuSeRC/val.jsonl").splitlines()))
    pairs = [(r["idx"], q) for r in data for q in r["passage"]["questions"]]
    selected = [(i,q["idx"]) for i,q in pairs
                if len(q["answers"]) == 4 and sum(a["label"] for a in q["answers"]) == 1]
    return dict(url=MU[0], sha256=MU[1], split="val", passages=len(data), questions=len(pairs),
                four_options_one_key=len(selected), distinct_passages=len({i for i,_ in selected}),
                passage_question_ids=selected)

def sample(path):
    import pyarrow.parquet as pq
    rows = sorted(pq.read_table(path).to_pylist(), key=lambda r:r["id"])
    data, ref, counts, used = [], {}, {}, set()
    for topic, pattern in GROUPS.items():
        rx = re.compile(pattern, re.I)
        pool = {}
        for r in rows:
            text = r["context"]
            key = " ".join(text.casefold().split())
            if key in used or not 280 <= len(text) <= 1150:
                continue
            if not rx.search(text[:170]) and len(rx.findall(text)) < 2:
                continue
            answers = r["answers"]
            if not answers["text"] or not answers["answer_start"]:
                continue
            a, start = answers["text"][0], answers["answer_start"][0]
            if a.strip() and start >= 0 and text[start:start+len(a)] == a:
                pool.setdefault(key, r)
        counts[topic] = len(pool)
        if len(pool) < 10:
            raise ValueError(f"Too few passages for {topic}")
        for key in sorted(pool, key=lambda k:sha(f"42:{pool[k]['id']}".encode()))[:10]:
            r = pool[key]
            used.add(key)
            uid = f"sberquad-val-{r['id']}"
            data.append(dict(id=uid,topic=topic,quote=r["context"]))
            ref[uid] = dict(question=r["question"],answers=r["answers"])
    if len(used) != 30 or len(ref) != 30:
        raise ValueError("Duplicate passage or identifier")
    write("sberquad30.json", data)
    write("reference.json", ref)
    write("manifest.json", dict(url=SBER[0], sha256=SBER[1], split="validation",
          questions=len(rows), distinct_contexts=len({r["context"] for r in rows}),
          eligible_by_group=counts, seed=42, ids=[r["id"] for r in data],
          sample_sha256=sha((ROOT/"sberquad30.json").read_bytes())))
    print("SberQuAD", counts, "selected", len(data))

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--parquet")
    p.add_argument("--muserc", help="Path to MuSeRC.zip or 'download' for optional audit")
    args = p.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        sample(source(args.parquet,SBER,temp))
        if args.muserc:
            stats = muserc(source(None if args.muserc=="download" else args.muserc, MU, temp))
            print("MuSeRC",stats["four_options_one_key"],"of",stats["questions"],"questions")
            write("muserc.json",stats)
