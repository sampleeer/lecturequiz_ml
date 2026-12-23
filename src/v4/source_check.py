"""Optional provenance check against the local text cache and original RL slides."""
import json,re,hashlib,subprocess
from pathlib import Path
from validate import inputs
from sources import split
data=inputs()
p=Path('../corpus.json')
docs=dict(zip(json.loads(Path('base.json').read_text())['lectures'], json.loads(p.read_text())))
sha=lambda file:hashlib.sha256(file.read_bytes()).hexdigest()
report=dict(corpus=sha(p),pages=sum(map(len,docs.values())),files={},normalized=[])
for r in data['train']+data['valid']:
    page=docs[r['lecture']][r['page']-1]
    assert r['quote'] in list(split(page))
    if r['quote'] not in page:report['normalized'].append(r['id'])
for n in (7,8):
    file=Path.home()/f'Downloads/Lecture {n}.pdf'
    pages=subprocess.check_output(['pdftotext',str(file),'-'],stderr=subprocess.DEVNULL).decode().split('\f')
    report['files'][file.name]=sha(file)
    for r in data['test']:
        if r['lecture']==f'r{n}':
            assert r['quote'] in ' '.join(pages[r['page']-1].split())
print(report)
Path('sources.json').write_text(json.dumps(report,indent=2))
