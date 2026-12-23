"""Verify artifacts and independently rebuild the app and analysis offline."""
from pathlib import Path
import tempfile,hashlib,subprocess,sys,shutil
here=Path(__file__).resolve().parent
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
rebuilt='edited.json extended.json metrics.json lab.html review.html review_id.json blind_key.json demo/bank.json demo/index.html demo/n1-10-42.json demo/e1-10-42.json variants.json'.split()
if not __debug__:sys.exit('Run without -O')
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    for line in (here/'SHA256SUMS').read_text().splitlines():
        digest,name=line.split('  ')
        if sha(here/name)!=digest:sys.exit('Изменился файл '+name)
        if name not in rebuilt:
            (root/name).parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(here/name,root/name)
    def run(*cmd):subprocess.run(cmd,cwd=root,check=True)
    for name in ('validate','edit_bank','audit','publish','lab'):run(sys.executable,name+'.py')
    run('node','test.js')
    for k in ['n1','e1']:run('node','demo/quiz.js','--verify','demo/'+k+'-10-42.json')
    for name in rebuilt:
        if sha(root/name)!=sha(here/name):sys.exit('Не совпало '+name)
    print('Проверено файлов до байта —',len(rebuilt))
