import json
from pathlib import Path
from author import route,propose
from inference import Engine,write
slides=json.loads(Path('slides.json').read_text())
engine=Engine('run','../../v5/weights','../../model')
text={s['id']:s for i,s in enumerate(slides) if route(s,42+i)[0]=='text'}
write(Path('run/proposals.json'),propose(engine,text))
