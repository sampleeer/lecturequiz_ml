"""Small independent local experiment for offline inference."""
import json,subprocess,sys,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
os.environ['HF_HUB_OFFLINE']='1'
samples=json.loads(Path('tasks.json').read_text())
Path('mlx-data').mkdir(exist_ok=True)
for part in ['train','valid','test']:
    with open(f'mlx-data/{part}.jsonl','w') as f:
        for i,s,k,p,y in samples:
            if k=='generate' and part==s:
                print(json.dumps(dict(messages=[dict(role='user',content=p),dict(role='assistant',content=y)]),ensure_ascii=False),file=f)
subprocess.run([sys.executable,'-m','mlx_lm','lora','--model','../model','--data','mlx-data','--train','--test','--seed','42','--mask-prompt','--batch-size','2','--iters','45','--num-layers','4','--learning-rate','0.00005','--max-seq-length','512','--val-batches','-1','--test-batches','-1','--steps-per-eval','15','--steps-per-report','5','--save-every','15','--adapter-path','local-adapter'],check=True)
