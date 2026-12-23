import json,tempfile,unittest
from pathlib import Path
from safeguards import warnings,screen
from compare import dataset,human,annotate
from author import route,stem
from validate import formula_check,check
from pipeline import run,summary
from inference import Engine

S=dict(id='test',topic='Вычисления',page=3,quote='Устройство для обработки графики — GPU.')
X=dict(line=1,q='Какое устройство используется для обработки графики?',answer='GPU',wrong=['RAM','SSD','ROM'],why='Это графический процессор.')

class Toy:
    def __init__(self,d,fail=False):
        self.root=Path(d)
        self.fail=fail
        self.stages=[]
    def run(self,stage,tasks,limit=160,letters=''):
        if tasks:self.stages.append(stage)
        out={}
        for k,p in tasks.items():
            if letters:
                assert X['why'] not in p
                if letters=='ABC':
                    label='A' if p.split('Ответ студента: ')[-1].startswith('GPU') else 'B'
                    if (stage=='initial_option' or self.fail) and 'Ответ студента: SSD' in p:label='C'
                else:label=next(line[0] for line in p.splitlines() if line.endswith('. GPU'))
                out[k]={'label':label}
            else:
                item=({'wrong':X['wrong']} if stage=='distractors' else
                    {a:b for a,b in X.items() if a!='wrong'} if stage=='question' else X)
                out[k]=json.dumps(item)
        return out

class TestPipeline(unittest.TestCase):
    def test_routes_and_wrong_keys(self):
        slides=json.loads(Path('slides.json').read_text())
        for seed in range(100):
            n=0
            for i,s in enumerate(slides):
                path,x=route(s,i+seed)
                if path=='rule':
                    n+=1
                    self.assertTrue(formula_check(s,x),s['id'])
                    bad=dict(x,answer=x['wrong'][0],wrong=[x['answer'],*x['wrong'][1:]])
                    self.assertFalse(formula_check(s,bad))
            self.assertEqual(n,10)
        self.assertEqual(route(dict(quote=' '),0)[0],'no_text')
        self.assertEqual(route(dict(quote='ReLU и сети'),0)[0],'text')
    def test_missing_why(self):
        self.assertTrue(stem(json.dumps(dict(X,why='')),S)['extractive_why'])
        self.assertIsNone(stem(json.dumps(dict(X,line=-1,why='')),S))
    def test_blind_and_retry(self):
        with tempfile.TemporaryDirectory() as d:
            engine=Toy(d)
            study=run([S],engine)
            self.assertEqual(len(study['test']['attempts']),2)
            self.assertTrue(study['test']['accepted'])
            self.assertEqual(summary(study)['retry']['passed'],1)
            self.assertEqual(engine.stages.count('repair'),1)
            self.assertIn('distractors',engine.stages)
    def test_reject_after_one_retry(self):
        with tempfile.TemporaryDirectory() as d:
            engine=Toy(d,True)
            study=run([S],engine)
            self.assertIsNone(study['test']['accepted'])
            self.assertEqual(engine.stages.count('repair'),1)
    def test_source_required(self):
        with tempfile.TemporaryDirectory() as d:
            r=check(Toy(d),{'test':S},{'test':dict(X,line=12)},{'test':'text'},'x')['test']
            self.assertTrue(r['judge_ok'])
            self.assertFalse(r['passed'])
    def test_shape_and_abstention(self):
        with tempfile.TemporaryDirectory() as d:
            e=Toy(d)
            study=run([dict(S,quote='')],e)
            self.assertEqual(study['test']['decision'],'no_text')
            self.assertFalse(e.stages)
            r=check(e,{'test':S},{'test':dict(X,wrong=['A','a','B'])},{'test':'text'},'x')['test']
            self.assertEqual(r['status'],'options')
            self.assertFalse(e.stages)
    def test_quantity_order(self):
        y=dict(X,answer='Мало лёгких задач и много сложных',
               wrong=['Много сложных задач и мало лёгких','Много лёгких задач и мало сложных','Одинаково'])
        self.assertEqual(len(warnings(y)),1)
        self.assertFalse(warnings(dict(y,wrong=['Ничего','Много лёгких задач и мало сложных','Одинаково'])))
        self.assertTrue(warnings(dict(X,q='Когда нужен GPU?',answer='GPU (Graphics Processing Unit)')))
    def test_pilot_replay(self):
        original=json.loads(Path('run/results.json').read_text())
        engine=Engine('run','unused','unused',True)
        with tempfile.TemporaryDirectory() as d:
            engine.root=Path(d)
            result=run(json.loads(Path('slides.json').read_text()),engine,'baseline.jsonl')
            self.assertEqual(result,original)
            self.assertEqual(len(engine.cache),len(engine.used))
            scored=annotate(screen(result))
            self.assertEqual(scored['unique']['direct']['ready'],14)
            self.assertEqual(scored['unique']['routing']['ready'],20)
            self.assertEqual(scored['ready']['guarded']['available'],10)
            self.assertEqual(scored['ready']['guarded']['ready_text'],0)
    def test_human_scoring(self):
        data=screen(json.loads(Path('run/results.json').read_text()))
        tasks,_=dataset(data)
        self.assertEqual(len(tasks),73)
        with tempfile.TemporaryDirectory() as d:
            files=[]
            for name in ['x','y']:
                f=Path(d)/name
                f.write_text(json.dumps(dict(reviewer=name,marks={k:dict(choice=t['item']['answer'],checks=[True]*7) for k,t in tasks.items()})))
                files.append(f)
            self.assertEqual(len(human(data,files)['accepted']),10)
            with self.assertRaises(ValueError):human(data,[files[1],files[1]])
