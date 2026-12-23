import json,tempfile,unittest,copy
from pathlib import Path
from experiment import getlog,frozen,ROOT,validate
from analyze import original,evaluate_log,load_notes,rows,summary,expert,binary
from compare import dataset
from safeguards import screen
from view import build

class JudgeStudy(unittest.TestCase):
    def test_blind_replay(self):
        jobs=frozen()
        self.assertEqual(len(jobs),73)
        self.assertEqual(sum(len(x) for x in jobs.values()),438)
        self.assertEqual(set(jobs),set(load_notes()))
        previous=evaluate_log()
        self.assertEqual(sum(x['judge_ok'] for x in previous.values()),2)
        self.assertEqual(sum(x['stable_key'] for x in previous.values()),53)
        self.assertEqual(sum(x['labels'][1:].count('A') for x in previous.values()),144)

    def test_denominators(self):
        self.assertEqual(binary([(True,True),(True,False),(False,False),(False,True)])['f1'],.5)
        self.assertEqual(binary([(False,True)])['recall'],0)
        self.assertIsNone(binary([(False,True)])['precision'])

    def test_bad_labels(self):
        from experiment import SPEC,sha
        g=next(iter(frozen().values()))
        rec=dict(values=[y for _,j,y in g],jobs_sha=sha([j for _,j,_ in g]),model_sha=SPEC['files']['model.safetensors']['sha'])
        validate(rec,g)
        rec['values'][0]['label']='Z'
        with self.assertRaises(AssertionError):validate(rec,g)

    def test_real_log(self):
        path=ROOT/'results/gemma.jsonl'
        if not path.exists():self.skipTest('Нет выгрузки Gemma')
        log=getlog(path)
        versions=rows(log)
        self.assertEqual({t['blind'] for t in versions},set(dataset(screen(original()))[0]))
        stats=summary(versions)
        for k,n in [('all',73),('generated',63),('direct',26),('initial_text',19),('repair',18),('rules',10)]:
            for m in ['gemma','qwen']:
                x=stats[k][m]
                self.assertEqual(x['n'],n)
                self.assertEqual(sum(x['distractors'].values()),3*n)
                self.assertLessEqual(x['judge_ok'],x['stable_key'])
        self.assertEqual(stats['generated']['gemma']['unique']['positive'],30)
        self.assertEqual(stats['generated']['gemma']['ready']['positive'],2)
        self.assertEqual(len(stats['workflow']['qwen']['after_guards']),10)
        with tempfile.TemporaryDirectory() as d:
            paths=[]
            for code in ('R1','R2'):
                p=Path(d)/code
                p.write_text(json.dumps(dict(reviewer=code,marks={r['blind']:dict(choice=r['item']['answer'],checks=[True]*7) for r in versions})))
                paths.append(p)
            a=expert(versions,paths)
            self.assertEqual(a['ready']['gemma']['tp'],stats['all']['gemma']['judge_ok'])
            self.assertEqual(a['agreement']['agreement'],1)
            with self.assertRaises(ValueError):expert(versions,[paths[0],paths[0]])
if __name__=='__main__':unittest.main()
