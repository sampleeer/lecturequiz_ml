"""Pin Hugging Face model revisions, verify downloads, resume unfinished byte ranges."""
from pathlib import Path
import json,subprocess,hashlib,concurrent.futures as cf,os,sys,time
model='mlx-community/Qwen3-4B-Instruct-2507-4bit'
target=Path('weights'); target.mkdir(exist_ok=True)
lock=Path('models.json')
def request(url,*opts):
    return subprocess.check_output(['curl','-fsSL','--retry','2','--max-time','60',*opts,url])
if not lock.exists():
    specs={}
    for name in (model,'Qwen/Qwen3-8B'):
        meta=json.loads(request('https://huggingface.co/api/models/'+name+'?blobs=true'))
        assert meta['id'].lower()==name.lower()
        specs[name]=dict(revision=meta['sha'],files={r['rfilename']:dict(size=r['size'],sha=r.get('lfs',{}).get('sha256',r.get('blobId'))) for r in meta['siblings'] if r['rfilename'].endswith(('.json','.txt','.safetensors','.jinja')) and '/' not in r['rfilename']})
    lock.write_text(json.dumps(specs,indent=2))
s=json.loads(lock.read_text())[model]
print(s,flush=True)
for f,values in sorted(s['files'].items(),key=lambda x:x[1]['size']):
    if not f.endswith(('.json','.safetensors','.txt','.jinja')) or Path(f).name!=f:raise ValueError(f)
    url='https://huggingface.co/'+model+'/resolve/'+s['revision']+'/'+f+'?download=true'
    file=target/f
    n=values['size']
    def valid(path):
        if not path.exists() or path.stat().st_size!=n:return False
        h=hashlib.sha256() if len(values['sha'])==64 else hashlib.sha1(f'blob {n}\0'.encode())
        with path.open('rb') as fp:
            for chunk in iter(lambda:fp.read(2**20),b''):h.update(chunk)
        return h.hexdigest()==values['sha']
    if valid(file):continue
    tmp=target/(f+'.partial')
    if n<12*1024**2:
        tmp.write_bytes(request(url))
    else:
        size=8*1024**2
        resume=tmp.exists() and tmp.stat().st_size==n
        with tmp.open('ab') as fp:fp.truncate(n)
        journal=target/(f+'.done')
        if not resume:journal.write_text('')
        done=set(journal.read_text().split()) if journal.exists() else set()
        def part(i):
            if str(i) in done:return i
            end=min(i+size,n)
            off=i
            with tmp.open('r+b') as fp:
                fp.seek(i)
                for k in range(20):
                    res=subprocess.run(['curl','-fsSL','--max-time','38','--range',f'{off}-{end-1}',url],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
                    if res.stdout and len(res.stdout)<=end-off:
                        fp.write(res.stdout);off+=len(res.stdout)
                        if off==end:return i
                    else:time.sleep(min(10,k+1))
            raise ValueError(i)
        with cf.ThreadPoolExecutor(7) as ex:
            futures=[ex.submit(part,i) for i in range(0,n,size)]
            for j,future in enumerate(cf.as_completed(futures)):
                i=future.result()
                if str(i) not in done:
                    with journal.open('a') as fp:print(i,file=fp)
                if j%10==0:print(j+1,len(futures),flush=True)
    if not valid(tmp):
        if n>=12*1024**2:journal.write_text('')
        raise ValueError(f)
    tmp.replace(file)
    print('Verified',f,flush=True)
