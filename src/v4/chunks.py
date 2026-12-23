import json,subprocess,hashlib,concurrent.futures as cf
from pathlib import Path
out=Path('qa')
info=json.loads(Path('qa_revision.json').read_text())
url='https://huggingface.co/'+info['name']+'/resolve/'+info['revision']+'/model.safetensors?download=true'
n=709080904
size=8*1024**2
def download(start):
    dest=out/(str(start)+'.chunk')
    end=min(n,start+size)
    for i in range(4):
        if dest.exists() and dest.stat().st_size==end-start:return dest
        subprocess.run(['curl','-fsSL','--max-time','90','-r',f'{start}-{end-1}',url,'-o',str(dest)])
    assert dest.stat().st_size==end-start
    return dest
with cf.ThreadPoolExecutor(6) as pool:
    with open(out/'model.assembled','wb') as fp:
        for i,path in enumerate(pool.map(download,range(0,n,size))):
            fp.write(path.read_bytes())
            if i%10==0:print(i,flush=True)
f=out/'model.assembled'
assert hashlib.sha256(f.read_bytes()).hexdigest()=='914ea4c6ed9ad12f0e7483d2568a9e88161a4b42c18ba1b1f3710ba0282bc576'
f.replace(out/'model.safetensors')
