"""Small integration fixture without model dependencies. Writes only to a temporary directory."""
import os,shutil,tempfile,subprocess
from pathlib import Path
import json
from validate import inputs
from publish import blind,build
from common import package
from lab import create_lab
def smoke():
    data=inputs()
    root=Path.cwd()
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        for f in ['base.json','view.html','lab-template.html','review-template.html','demo/engine.js','demo/quiz.js','test.js','review.py']:
            (folder/f).parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(f,folder/f)
        os.chdir(folder)
        try:
            run={'train':[],'valid':[],'teacher':[dict(r,teacher='test') for r in data['train']+data['valid']]}
            notes={}
            for name in ['before','after']:
                run[name]=[dict(**package(r,'test',name),errors=['format']) for r in data['test']]
                for r in run[name]:notes[name+'/'+r['id']]=dict(q='test',ok=False,note='test')
                Path('mlx-'+name+'.json').write_text('{"request":{},"items":[]}')
            Path('assessment.json').write_text(json.dumps(notes))
            for f in ('edited','verification'):Path(f+'.json').write_text('[]')
            blind(run);build(data,run);create_lab(data,run)
            for path in ('demo/index.html','review.html','lab.html'):
                script=Path(path).read_text().split('<script>')[1].split('</script>')[0]
                subprocess.run(['node','--check'],input=script.encode(),check=True)
            subprocess.run(['node','test.js'],check=True)
        finally:os.chdir(root)
if __name__=='__main__':smoke()
