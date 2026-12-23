"""Public MLX snapshot only. No model code is downloaded or executed."""
import concurrent.futures, json, hashlib, subprocess, time, sys, shutil
from pathlib import Path
spec=json.loads(Path(__file__).with_name('gemma.json').read_text())
dest=Path(sys.argv[1])
dest.mkdir(exist_ok=True,parents=True)
base='https://huggingface.co/mlx-community/gemma-3-text-4b-it-4bit/resolve/4f665a4c50ecfe4ecdc34056ab52fe3e3c4abf9e/'
def valid(file,n,ref):
    if not file.exists() or file.stat().st_size!=n:return False
    h=hashlib.sha256() if len(ref)==64 else hashlib.sha1(f'blob {n}\0'.encode())
    with file.open('rb') as f:
        for chunk in iter(lambda:f.read(2**20),b''):h.update(chunk)
    return h.hexdigest()==ref

def get(name,meta):
    assert Path(name).name==name and name.endswith(('.model','.safetensors','.json'))
    n,ref=meta['size'],meta['sha']
    file=dest/name
    if valid(file,n,ref):return
    if file.exists():raise ValueError('Different file '+name)
    partial=dest/(name+'.part')
    journal=dest/(name+'.ranges')
    if not partial.exists():
        if shutil.disk_usage(dest).free<n+1600*1024**2:raise OSError('Insufficient disk space')
        journal.write_text('')
        partial.touch()
    done=set(journal.read_text().split())
    size=8*1024**2
    def part(i):
        if str(i) in done:return
        end=min(i+size,n)
        with partial.open('r+b') as out:
            out.seek(i)
            off=i
            for retry in range(8):
                r=subprocess.run(['curl','-fsSL','--max-time','55','--range',f'{off}-{end-1}',base+name+'?download=true'],capture_output=True)
                if r.stdout and len(r.stdout)<=end-off:
                    out.write(r.stdout)
                    off+=len(r.stdout)
                    if off==end:return
                else:
                    if retry==0:print(name,i,r.stderr[-120:],len(r.stdout),flush=True)
                    time.sleep(min(5,retry+1))
        raise RuntimeError((name,i))
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        futures={pool.submit(part,i):i for i in range(0,n,size)}
        for j,f in enumerate(concurrent.futures.as_completed(futures)):
            f.result()
            with journal.open('a') as log:print(futures[f],file=log)
            if j%25==0:print(name,j+1,len(futures),flush=True)
    if not valid(partial,n,ref):
        journal.write_text('')
        raise ValueError('Integrity error: '+name)
    partial.replace(file)
    print('Verified',name,flush=True)
for name,meta in sorted(spec['files'].items(),key=lambda x:x[1]['size']):get(name,meta)
