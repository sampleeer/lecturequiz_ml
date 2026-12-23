from pathlib import Path
import json
def load(name):
    return json.loads(Path(name).read_text())
def dump(name,data):
    Path(name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':
    data=load('../v5/study.json')['open']
    dump('slides.json',data)
    dump('previous.json',dict(lectures={k:v for k,v in load('../v5/previous.json')['lectures'].items() if k in ('n1','n3','e1')}))
    dump('baseline.json',[r for r in load('../v5/evaluation.json') if r['open']])
