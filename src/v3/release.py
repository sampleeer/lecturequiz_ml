from pathlib import Path
import zipfile,hashlib,subprocess,sys
files=[p for p in Path('.').rglob('*') if p.is_file() and p.parts[0] not in ('__pycache__','e5','mlx-data') and not p.name.startswith('00000') and p.name!='SHA256SUMS' and p.suffix!='.log']
files+= [Path('train-local.log')]
Path('SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p)+'\n' for p in sorted(files)))
subprocess.run([sys.executable,'reproduce.py'],check=True)
with zipfile.ZipFile('../LectureQuiz-v3.zip','w') as z:
    for p in sorted(files+[Path('SHA256SUMS')]):z.writestr(zipfile.ZipInfo('v3/'+str(p)),p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
