import json, tempfile, unittest, re
from pathlib import Path
from evaluate import parse, paired, kappa, review, flags, study
from rules import build, bank
from generate import prompt

class Tests(unittest.TestCase):
    slides=json.loads(Path('slides.json').read_text())
    def test_numeric(self):
        for seed in range(100):
            items=bank(self.slides,seed)
            self.assertEqual(len(items),10)
            for record in items:
                x=record['item']
                self.assertEqual(parse(json.dumps(x))[1],'ok')
                sid=record['slide']['id']
                q,answer=x['q'],x['answer']
                ns=list(map(int,re.findall('[0-9]+',q)))
                if sid=='n1-37': self.assertEqual(int(answer),sum(max(0,i) for i in [-ns[0],ns[1]]))
                if sid=='n1-40': self.assertEqual(int(answer),-ns[0]/10)
                if sid=='n1-53': self.assertEqual(int(answer),sum(a*b for a,b in zip([2,-1],ns[2:4])))
                if sid=='n1-60': self.assertEqual(int(answer),ns[0])
                if sid=='n1-90': self.assertEqual(int(answer),ns[0]/2)
                if sid=='e1-73': self.assertEqual(int(answer),ns[0]+2)
                if sid=='e1-79': self.assertEqual(answer,'1 × 1')
                if sid=='e1-105':
                    one={'YOLO','SSD','RetinaNet'}
                    self.assertEqual(answer in one,'одностадийным' in q)
                    self.assertTrue(all((w in one)!=(answer in one) for w in x['wrong']))
                if sid=='n3-103':self.assertEqual(answer,'0')
                if sid=='n3-136':self.assertEqual(int(answer),262144*ns[-1])
    def test_abstain(self):
        for text in ['ReLU','ReLU(x) = { 1, if x < 0, x, if x ≥ 0.', 'См. рисунок', '','LSTM']:
            self.assertIsNone(build({'quote':text}))
    def test_format(self):
        x=dict(q='Как?',answer='ёж',wrong=['ЕЖ.','два','три'],why='ответ')
        self.assertEqual(parse(json.dumps(x))[1],'options')
        x['wrong'][0]='нет'
        self.assertEqual(parse('```json\n'+json.dumps(x)+'\n```')[1],'ok')
        for s in ['{}','null','[1]','ошибка','{"q":[]}', '{"q":null}']:
            self.assertFalse(parse(s)[0])
    def test_pair(self):
        self.assertAlmostEqual(paired(dict.fromkeys(range(6),0),dict.fromkeys(range(6),1))['p_exact'],.03125)
        self.assertEqual(kappa([1,0],[1,0])['kappa'],1)
        self.assertIsNone(kappa([1],[1])['kappa'])
    def test_rating(self):
        rows=study({'S':'run.jsonl'})
        marks={x['blind']:dict(choice=x['item']['answer'],checks=[True]*7) for x in rows if x['item']}
        with tempfile.TemporaryDirectory() as d:
            files=[Path(d)/str(i) for i in range(2)]
            for f in files:f.write_text(json.dumps(dict(reviewer=f.name,marks=marks)))
            result=review(rows,files)
            self.assertEqual(result['consensus']['arms']['SA']['passed'],16)
            self.assertEqual(result['consensus']['arms']['SA']['n'],30)
            with self.assertRaises(ValueError):review(rows,[files[0],files[0]])
    def test_journal(self):
        if not Path('metrics.json').exists():self.skipTest('replay after build')
        from build import inspect
        rows=study()
        self.assertEqual(len(rows),120)
        self.assertEqual(len(inspect(rows)),3)
        self.assertEqual({r['arm'] for r in rows},{'SA','SB','LA','LB'})
if __name__=='__main__':unittest.main()
