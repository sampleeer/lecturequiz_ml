import json,subprocess
from pathlib import Path
out=Path('qa')
out.mkdir(exist_ok=True)
def curl(url,*args):
    return subprocess.check_output(['curl','-fsSL','--retry','2','--max-time','420',url,*args])
name='MilyaShams/rubert-russian-qa-sberquad'
spec=Path('qa_revision.json')
if spec.exists():
    info=json.loads(spec.read_text())
else:
    meta=json.loads(curl('https://huggingface.co/api/models/'+name))
    names=[s['rfilename'] for s in meta['siblings']]
    print(names,flush=True)
    files=[f for f in names if f in ('model.safetensors','config.json','vocab.txt','tokenizer_config.json','tokenizer.json','special_tokens_map.json')]
    assert 'model.safetensors' in files
    info=dict(name=name,revision=meta['sha'],files=files)
    spec.write_text(json.dumps(info,indent=2))
for file in info['files']:
    assert Path(file).name==file
    if not (out/file).exists():
        print('Downloading',file,flush=True)
        tmp=out/(file+'.part')
        curl('https://huggingface.co/'+name+'/resolve/'+info['revision']+'/'+file,'-o',str(tmp))
        tmp.replace(out/file)

import hashlib
assert hashlib.sha256((out/'model.safetensors').read_bytes()).hexdigest()=='914ea4c6ed9ad12f0e7483d2568a9e88161a4b42c18ba1b1f3710ba0282bc576'
