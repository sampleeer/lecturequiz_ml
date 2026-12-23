from pathlib import Path
import json,concurrent.futures as cf,subprocess
out=Path('qa')
info=json.loads(Path('qa_revision.json').read_text())
url='https://huggingface.co/'+info['name']+'/resolve/'+info['revision']+'/model.safetensors'
n=709080904
size=8*1024**2
def download(start):
    dest=out/(str(start)+'.chunk')
    tmp=dest.with_suffix('.resume')
    end=min(n,start+size)
    for i in range(18):
        if dest.exists() and dest.stat().st_size==end-start:return
        offset=tmp.stat().st_size if tmp.exists() else 0
        if offset==end-start:
            tmp.replace(dest)
            print('Done',start,flush=True)
            return
        response=subprocess.run(['curl','-fsSL','--max-time','35','-r',f'{start+offset}-{end-1}',url+'?download=true'],stdout=subprocess.PIPE)
        if response.stdout and len(response.stdout)<=end-start-offset:
            with tmp.open('ab') as fp:fp.write(response.stdout)
with cf.ThreadPoolExecutor(4) as pool:list(pool.map(download,reversed(range(0,n,size))))
