import unittest,tempfile
from extract import read,write,D,R,windows
from graph_auto import equivalent,lookup,build,evidence,norm
from compare_auto import inputs,decode
from audit import score,summarize
from lecture import load_file
class Rules(unittest.TestCase):
    def test_strict_evidence(self):
        self.assertTrue(evidence('KV-кеш','KV‑КЭШ И МЕТОДЫ'))
        self.assertTrue(evidence('RoI Align','Применяем ROI Align.'))
        self.assertFalse(evidence('Adam','Nadam и AdamW'))
        self.assertFalse(evidence('U-Net','U-Net++'))
        self.assertFalse(evidence('ReLU','LReLU'))
        self.assertTrue(equivalent('LSTM','Long short-term memory'))
        self.assertFalse(equivalent('ResNet','ResNeXt'))
    def test_parentheses(self):
        from aliases import distinct
        self.assertFalse(distinct(['ActivateOrNot','ACON'],['Сеть ActivateOrNot (ACON).']))
        self.assertTrue(distinct(['GRU','LSTM'],['GRU и LSTM']))
    def test_unsupported(self):
        pages={'s':['Alpha, Beta, Gamma'],'z':['Alpha, Delta']}
        out={'s-1':'group | Alpha | Beta | Fake','z-1':'group | Alpha | Delta'}
        g=build(pages,out)
        self.assertEqual(len(g['rejected']),1)
        self.assertEqual([x['text'] for x in lookup(g,'s','alpha','model')],['Beta'])
        self.assertEqual(lookup(g,'s','Other'),[])
        self.assertEqual(lookup(g,'z','Alpha')[0]['text'],'Delta')
        self.assertEqual(decode('bad json'),[])
    def test_windows(self):
        pages=read(D/'pages.json')
        self.assertEqual(len(list(windows(pages))),25)
        self.assertEqual({i for k,w in windows(pages) for i in w},{f'{k}-{j+1}' for k,v in pages.items() for j,_ in enumerate(v)})
    def test_sample(self):
        g=build(load_file(D/'sample.json'),{})
        self.assertEqual({norm(t['text']) for t in lookup(g,'doc','Nadam')},{'adagrad','adam','rmsprop'})
        with tempfile.TemporaryDirectory() as tmp:
            src=D.__class__(tmp)/'empty.json'
            write(src,[''])
            with self.assertRaises(ValueError):load_file(src)
class Pilot(unittest.TestCase):
    def test_edges(self):
        g=read(R/'graph.json')
        pages=read(D/'pages.json')
        for gid,group in g['groups'].items():
            for k,ids in group['terms'].items():
                n=g['nodes'][k]
                self.assertEqual(n['deck'],group['deck'])
                self.assertIn(gid,n['groups'])
                self.assertTrue(ids)
                for i in ids:
                    deck,page=i.split('-')
                    self.assertEqual(deck,n['deck'])
                    self.assertTrue(evidence(n['label'],pages[deck][int(page)-1]),(gid,n['label'],i))
    def test_no_manual_dependence(self):
        pages=read(D/'pages.json')
        self.assertEqual(build(pages,read(R/'taxonomy.json')),read(R/'graph.json'))
        self.assertFalse(any('E2' in v or 'E4' in v for v in read(R/'auto.json').values()))
    def test_scores(self):
        rows=score(D/'audit.json')
        self.assertEqual(len(rows),12*8+8*6)
        self.assertEqual(summarize(rows),read(R/'summary.json'))
        for x in rows:self.assertTrue(x['P']<=x['slots']<=3)
        self.assertEqual(len(inputs()),20)
    def test_blind(self):
        raw=(R/'blind.html').read_text()
        self.assertEqual(raw.count('<section data-j='),len(read(R/'pairs.json')))
        self.assertNotIn('"grade":',raw)
        self.assertNotIn('"why":',raw)
if __name__=='__main__':unittest.main()
