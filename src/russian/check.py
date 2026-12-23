"""Offline smoke tests only. Does not download or run language models."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import zipfile
import nbformat
import score

def check():
    root = Path(__file__).resolve().parent
    original = nbformat.read(root/"SciQ30_v61.ipynb",4)
    for book,tag,sample in [
            ("SciQ30_v61.ipynb","sciq30v61","sciq-en"),
            ("SciQ30_RU_v61.ipynb","sciq30ru61","sciq-ru"),
            ("SberQuAD30_v61.ipynb","sberquad30v61","sberquad30")]:
        nb = nbformat.read(root/book,4)
        nbformat.validate(nb)
        assert all(not c.outputs for c in nb.cells[1:])
        assert nb.cells[1].source == original.cells[1].source
        assert nb.cells[2].source.rsplit("\nslides=",1)[0] == original.cells[2].source.rsplit("\nslides=",1)[0]
        assert nb.cells[3].source == original.cells[3].source.replace("sciq30v61",tag)
        compile(nb.cells[3].source,"gpu","exec")
        env = {}
        exec(nb.cells[2].source,env)
        rows = env["slides"]
        assert rows == score.load(root/(sample+".json")) and len(rows)==30
        assert all(set(r)=={"id","quote","topic"} for r in rows)
        if sample=="sberquad30":
            ref = score.load(root/"reference.json")
            for r in rows:
                a = ref[r["id"]]["answers"]
                start, text = a["answer_start"][0], a["text"][0]
                assert r["quote"][start:start+len(text)]==text
        def mock(jobs):
            out = []
            for j in jobs:
                if j.startswith("Выдели"):
                    x = {}
                elif "Поле line" in j:
                    p = j.split("\n1. ")[1].split("\n")[0]
                    x = dict(subject=p[:3],object=p[-3:],relation="пример",line=1)
                else:
                    x = dict(q="Тест?",answer="верно",wrong=["один","два","три"],why="пример")
                out.append(json.dumps(x))
            return out
        with tempfile.TemporaryDirectory() as d:
            with redirect_stdout(io.StringIO()):
                result=env["run_study"](rows,mock,lambda jobs:["C"]*len(jobs),d,score.MODELS)
                assert result==env["run_study"](rows,None,None,d,score.MODELS)
            result["stages"]["E4"][0]={}
            path = Path(d)/"mock.zip"
            with zipfile.ZipFile(path,"w") as f:
                f.writestr("experiment.json",json.dumps(result))
            name,run = score.read_run(path)
            assert name == sample
            keys,data = score.sheet(name,run)
            assert len(keys)==59
            reviews = [dict(version=data["version"],results={
                r["id"]:dict(answer=r["correct"],decision="Принять") for r in data["tasks"]["full"]
            }) for _ in range(2)]
            ok = score.accepted(keys,data,reviews)
            assert len(ok["E1"])==30 and len(ok["E4"])==29
            assert "-3.3" in score.diff(ok["E1"],ok["E4"],30)
            reviews[1]["results"]["1"]["answer"] = 4
            assert sum(map(len,score.accepted(keys,data,reviews).values()))==58
        print(book,"OK — 30 inputs, unchanged v6.1 code, mocked generation, cache and scoring")
    assert [r["id"] for r in score.load(root/"sciq-en.json")]==[r["id"] for r in score.load(root/"sciq-ru.json")]
if __name__=="__main__":
    check()
