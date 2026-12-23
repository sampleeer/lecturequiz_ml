import unittest
from combine import *
from evaluate_typed import aggregate,score
class Rules(unittest.TestCase):
    def test_position(self):
        for text in ['["A"]','["A","S","V"]','["A","!"]','bad']:
            self.assertEqual(parse(text,2),['?','?'])
        self.assertEqual(parse('["A","S"]',2),['A','S'])
    def test_name(self):
        labels,bad=unpack('{"альтернативы":["Aaa","Bbb","Fake"],"части":["Aaa"]}', ['Aaa','Bbb','Ccc'])
        self.assertEqual(labels,{'aaa':'?','bbb':'A','ccc':'U'})
        self.assertEqual(bad,['Fake'])
    def test_written_form(self):
        self.assertEqual(link('Backpropagation','backprop',[]),'S')
        self.assertEqual(link('MobileNet','MobileNetV2',[]),'V')
        self.assertEqual(link('MobileNetV2','MobileNet',[]),'G')
        self.assertEqual(link('ACON','ActivateOrNot',['ActivateOrNot (ACON)']),'S')
        self.assertEqual(link('LReLU','Leaky ReLU',['Leaky ReLU, LReLU']),'S')
        self.assertIsNone(link('LReLU','Leaky ReLU',[]))
        self.assertIsNone(link('ResNeXt','ResNet',[]))
        self.assertIsNone(link('Adam','AdamW',[]))
    def test_corroboration(self):
        e=dict(rule=None,forward='G',reverse='G',name_code='G')
        self.assertTrue(conflict(e))
        self.assertFalse(conflict(dict(e,reverse='V')))
        self.assertFalse(conflict(dict(e,name_code='U')))
        self.assertTrue(conflict(dict(e,rule='S',name_code='U')))
    def test_order(self):
        xs={'x-1':dict(answer='Alpha',quote='Alpha')}
        p={'x-1':dict(E1=['One','Two'],A2=[],E3=[])}
        jobs=batches(xs,p)
        raw={k:json.dumps(['A' if v=='One' else 'X' for v in x['terms']]) for k,x in jobs.items()}
        edges,bad=make_edges(xs,p,{'x':[]},{'nodes':{}},jobs,raw)
        self.assertFalse(bad)
        self.assertEqual(edges['x-1']['one']['relation'],'A')
        self.assertEqual(edges['x-1']['two']['relation'],'X')
class Replay(unittest.TestCase):
    def test_controls(self):
        orig=read(R/'auto.json')
        es=read(OUT/'typed.json')
        for i,rs in read(OUT/'results.json').items():
            for m in ['A2','A4','E0']:self.assertEqual(rs[m],orig[i][m])
            for m in ['B4','T4','G4','F4','D4']:
                for t in rs[m]:self.assertTrue(es[i][norm(t)]['in_pool'])
            for t in rs['G4']:self.assertEqual(es[i][norm(t)]['name_code'],'A')
            for t in rs['T4']:self.assertEqual(es[i][norm(t)]['relation'],'A')
    def test_original(self):
        scores=aggregate(score(HERE/'audit.json'))
        self.assertEqual(scores,read(OUT/'summary.json'))
        for split in ['pilot','transfer']:
            for m in ['E0','A2','A4']:
                for k in ['n','slots','P','full','risk']:
                    self.assertEqual(scores[split][m][k],read(R/'summary.json')[split][m][k])
    def test_no_llm(self):
        import guard
        self.assertEqual(guard.run(),{i:r['R4'] for i,r in read(OUT/'results.json').items()})
    def test_blind(self):
        src=(OUT/'blind.html').read_text()
        self.assertEqual(src.count('<section data-j='),len(read(OUT/'pairs.json')))
        self.assertNotIn('"grade":',src)
        self.assertNotIn('"forward":',src)
if __name__=='__main__':unittest.main()
