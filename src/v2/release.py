import os,hashlib,zipfile,subprocess,sys
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
files=sorted('README.md author.py bank.json browser_test.py cards.txt e1-10-42.json e1.json engine.js index.html model.sha256 n1-10-42.json n1.json publish.py quiz.js release.py reproduce.py requirements-mlx.txt review-template.html review.html review.js sources.json test.js view.html'.split())
def digest(name):return hashlib.sha256(Path(name).read_bytes()).hexdigest()
Path('SHA256SUMS').write_bytes(''.join(f'{digest(f)}  {f}\n' for f in files).encode())
subprocess.run([sys.executable,'reproduce.py'],check=True)
with zipfile.ZipFile('../LectureQuiz-v2.zip','w') as z:
    for f in files+['SHA256SUMS']:
        info=zipfile.ZipInfo('v2/'+f)
        z.writestr(info,Path(f).read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
print(digest('../LectureQuiz-v2.zip'))
