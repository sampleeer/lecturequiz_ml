from pathlib import Path
import hashlib,zipfile,subprocess,sys
def files():
    for path in sorted(Path('.').iterdir()):
        if path.is_file() and path.name not in {'SHA256SUMS','compare5.py','receive.py'} and path.suffix in {'.py','.js','.md','.html','.zip','.ipynb','.json','.txt'}:yield path
if __name__=='__main__':
    Path('SHA256SUMS').write_text(''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.name+'\n' for f in files()))
    subprocess.run([sys.executable,'reproduce.py'],check=True)
    path=Path('../LectureQuiz-v5.zip')
    with zipfile.ZipFile(path,'w') as archive:
        for f in [*files(),Path('SHA256SUMS')]:
            info=zipfile.ZipInfo('v5/'+f.name,(2026,1,1,0,0,0))
            archive.writestr(info,f.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(path) as a:
        assert a.testzip() is None
        print(len(a.namelist()),'files',path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest())
