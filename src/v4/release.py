from pathlib import Path
import zipfile,hashlib,subprocess,sys
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
files=[p for p in Path('.').rglob('*') if p.is_file() and p.parts[0] in ('demo',p.name)
    and p.name not in ('SHA256SUMS','resume.py','chunks.py','pool.json','ranked.json','drafts.json')
    and p.suffix in ('.md','.txt','.sha256','.json','.html','.py','.js','.ipynb','.zip','.command')]
files.sort()
Path('SHA256SUMS').write_text(''.join(sha(p)+'  '+str(p)+'\n' for p in files))
subprocess.run([sys.executable,'reproduce.py'],check=True)
target=Path('../LectureQuiz-v4.zip')
with zipfile.ZipFile(target,'w') as z:
    for p in files+[Path('SHA256SUMS')]:
        info=zipfile.ZipInfo('v4/'+str(p))
        if p.suffix=='.command':info.external_attr=0o100755<<16
        z.writestr(info,p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
with zipfile.ZipFile(target) as z:assert z.testzip() is None
print(target,sha(target))
