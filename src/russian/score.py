"""Blind review and paired statistics for the three LectureQuiz v6.1 samples."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import random
import zipfile

ROOT = Path(__file__).resolve().parent
SAMPLES = ("sberquad30", "sciq-en", "sciq-ru")
ARMS = ("E1","E4")
MODELS = {"Qwen/Qwen3-4B-Instruct-2507":"cdbee75f17c01a7cc42f958dc650907174af0554",
          "Qwen/Qwen2.5-1.5B-Instruct":"989aa7980e4cf806f80c7fef2b1adb7bc71aa306"}

def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def read_run(path):
    with zipfile.ZipFile(path) as z:
        run = json.loads(z.read("experiment.json"))
    if run.get("protocol") != "6.1" or run.get("model") != MODELS:
        raise ValueError("Нужны v6.1 и зафиксированные ревизии моделей")
    sample = next((name for name in SAMPLES if run["slides"]==load(ROOT/(name+".json"))), None)
    if not sample:
        raise ValueError("Исходные тексты или их порядок не совпали")
    for rows in [run["edges"], run["facts"], *[run["stages"][k] for k in ARMS]]:
        if len(rows) != len(run["slides"]):
            raise ValueError("Неполный прогон")
    return sample, run

def technical(run):
    result = {}
    for key,rows in [("факт",run["facts"]),("связь",run["edges"])] + [
            ("формат "+arm,[r.get("item") for r in run["stages"][arm]]) for arm in ARMS]:
        result[key] = {s["id"] for s,r in zip(run["slides"],rows) if r}
    return result

def sheet(name, run):
    rng = random.Random(42)
    pairs = []
    for arm in ARMS:
        for src,row in zip(run["slides"],run["stages"][arm]):
            x = row.get("item")
            if not x:
                continue
            opts = [x["answer"],*x["wrong"]]
            if len(opts)!=4 or len(set(opts))!=4:
                raise ValueError("Некорректные варианты")
            rng.shuffle(opts)
            pairs.append(((arm,src["id"]),dict(q=x["q"],options=opts,correct=opts.index(x["answer"]),
                                              why=x["why"],quote=src["quote"])))
    rng.shuffle(pairs)
    keys,items = {},[]
    for i,(pair,item) in enumerate(pairs,1):
        keys[str(i)] = pair
        items.append(dict(id=str(i),**item))
    version = hashlib.sha256(json.dumps([name,keys,items],sort_keys=True).encode()).hexdigest()[:16]
    return keys,dict(version=version,tasks={"full":items})

def accepted(keys, data, reviews):
    if len(reviews)!=2 or any(review.get("version")!=data["version"] for review in reviews):
        raise ValueError("Нужны две оценки той же версии")
    ok = {arm:set() for arm in ARMS}
    for x in data["tasks"]["full"]:
        arm,src = keys[x["id"]]
        answers = [r["results"].get(x["id"],{}) for r in reviews]
        for y in answers:
            if (y.get("decision") not in ("Принять","Исправить","Отклонить")
                or type(y.get("answer"))!=int or not 0<=y["answer"]<=5):
                raise ValueError("Не все задания оценены")
        if all(y["answer"]==x["correct"] and y["decision"]=="Принять" for y in answers):
            ok[arm].add(src)
    return ok

def diff(first, second, n):
    win,loss = len(second-first),len(first-second)
    discordant = win+loss
    p = min(1.,2*sum(math.comb(discordant,i) for i in range(min(win,loss)+1))/2**discordant)
    return (f"{len(first)}/{n} → {len(second)}/{n}   Δ {100*(win-loss)/n:+.1f} п.п.   "
            f"плюс {win}, минус {loss}, одинаково {n-discordant}   McNemar p={p:.5f}")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    parser.add_argument("reviews",nargs="*")
    parser.add_argument("--paired-ru",help="Второй архив для сравнения английского и русского SciQ")
    args = parser.parse_args()
    name,run = read_run(args.archive)
    n = len(run["slides"])
    counts = technical(run)
    if args.paired_ru:
        other,ru = read_run(args.paired_ru)
        if (name,other)!=("sciq-en","sciq-ru") or args.reviews:
            parser.error("Нужны два архива SciQ v6.1 в порядке EN, RU без оценок")
        if [r["id"] for r in run["slides"]] != [r["id"] for r in ru["slides"]]:
            raise ValueError("Разные пары")
        print("Диагностика входного языка EN → RU, без оценки содержания")
        for key,passed in technical(ru).items():
            print(key,diff(counts[key],passed,n))
        return
    print(name, "• Техническая проверка")
    for key,passed in counts.items():
        print(key, f"{len(passed)}/{n}")
    keys, data = sheet(name,run)
    if not keys:
        print("Оба метода выдали 0 заданий. Оценивать содержание нечего.")
        return
    if not args.reviews:
        t = (ROOT/"review-template.html").read_text(encoding="utf8")
        t = t.replace('<option value="fixed">Заданный ключ</option>','').replace('<a href="lab.html">К сравнению</a>','')
        t = t.replace("фрагментом лекции","исходным фрагментом")
        path = ROOT / f"review-{name}-{data['version']}.html"
        path.write_text(t.replace("/*REVIEW*/",json.dumps(data,ensure_ascii=False).replace("<","\\u003c")),encoding="utf8")
        print(len(keys),"заданий для двух рецензентов",path)
        return
    if len(args.reviews)!=2 or Path(args.reviews[0]).samefile(args.reviews[1]):
        parser.error("Нужны два разных файла рецензентов")
    ok = accepted(keys,data,list(map(load,args.reviews)))
    print("Принято обоими без правок с верным ответом E1 → E4")
    print(diff(ok["E1"],ok["E4"],n))
    if not counts["связь"]:
        print("E4 не смог извлечь связи. Это технический отказ.")
if __name__=="__main__":
    main()
