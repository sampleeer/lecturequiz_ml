"""One-command check without model, PDF, network or pip."""
import hashlib,sys,subprocess,tempfile,shutil,json
from pathlib import Path
src=Path(__file__).resolve().parent
def digest(file): return hashlib.sha256(file.read_bytes()).hexdigest()
for row in (src/'SHA256SUMS').read_text().splitlines():
    expected,name=row.split('  ')
    if digest(src/name)!=expected:sys.exit('Изменился файл '+name)
with tempfile.TemporaryDirectory() as work:
    root=Path(work)
    outputs=['index.html','review.html','bank.json','n1-10-42.json','e1-10-42.json']
    for path in src.iterdir():
        if path.is_file() and path.name not in outputs and path.name!='slides-local.html':
            shutil.copyfile(path,root/path.name)
    def run(*cmd):subprocess.run(cmd,cwd=root,check=True)
    run(sys.executable,'publish.py')
    run('node','review.js')
    for key,query in [('n1','Сделай 10 вопросов по первой лекции Николенко, вариант 42'),('e1','Ефимова лекция 1 10 вопросов вариант 42')]:
        name=key+'-10-42.json'
        with (root/name).open('wb') as out:subprocess.run(['node','quiz.js',query],cwd=root,stdout=out,check=True)
        run('node','quiz.js','--verify',name)
    for name in outputs:
        if digest(root/name)!=digest(src/name):sys.exit('Не совпало '+name)
    run('node','test.js')
    print('OK — сборка пяти файлов совпала до байта')
