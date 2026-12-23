"""Recompute the dashboard and demo in isolation, using the original outputs."""
import hashlib,shutil,tempfile,subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
for s in (here/'SHA256SUMS').read_text().splitlines():
    digest,file=s.split('  ')
    if sha(here/file)!=digest:sys.exit('Изменился файл '+file)
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    for filename in ['bank.json','engine.js','samples.js','prepare.py','lexical.py','local.py','lecture_v3.zip','import_run.py','evaluate.py','decisions.json','review-template.html','full_search.json','votes.json','product.py','view.html','quiz.js','test.js']:
        shutil.copyfile(here/filename,root/filename)
    def run(*cmd,**opts):subprocess.run(cmd,cwd=root,check=True,**opts)
    for script in ['prepare','import_run','evaluate','product']:run(sys.executable,script+'.py')
    for k,q in [('n1','Николенко'),('e1','Ефимова')]:
        with (root/f'demo/{k}-10-42.json').open('wb') as f:run('node','demo/quiz.js',q+' лекция 1 10 вопросов вариант 42',stdout=f)
    run('node','test.js')
    for f in ['cards.json','tasks.json','audit.json','review.html','report.html','variants.json','demo/index.html','demo/n1-10-42.json','demo/e1-10-42.json']:
        if sha(root/f)!=sha(here/f):sys.exit('Не совпало '+f)
    print('Проверено 9 файлов. Совпадение до байта.')
