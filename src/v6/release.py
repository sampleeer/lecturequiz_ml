from verify import verify
from pathlib import Path
import tempfile,hashlib,zipfile,subprocess,sys
verify()
files=[p for p in sorted(Path('.').iterdir()) if p.is_file() and p.suffix in {'.py','.html','.js','.json','.tsv','.md','.ipynb'} and not p.name.startswith(('initial-','old'))]
sums=''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in files)
Path('SHA256SUMS').write_text(sums)
path=Path('../LectureQuiz-v6.zip')
with zipfile.ZipFile(path,'w') as archive:
    for f in files+[Path('SHA256SUMS')]:
        info=zipfile.ZipInfo('v6/'+f.name,(2026,1,1,0,0,0))
        archive.writestr(info,f.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
with tempfile.TemporaryDirectory() as d,zipfile.ZipFile(path) as z:
    assert z.testzip() is None
    z.extractall(d)
    subprocess.run([sys.executable,'verify.py'],cwd=Path(d)/'v6',check=True,stdout=subprocess.PIPE)
print('Verified release',len(files),path.stat().st_size)
