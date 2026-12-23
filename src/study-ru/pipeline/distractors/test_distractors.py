import unittest,json
from rank import BASE,read,build,items,peers,canon,parse,rank,term,query
from score import evaluate

class Pilot(unittest.TestCase):
    def test_frozen(self):
        data=items()
        self.assertEqual(len(data),12)
        self.assertEqual(data,read('items.json'))
        for x in data.values():
            self.assertTrue(x['quote'] and len(peers(x['answer']))>=3)
    def test_raw(self):
        self.assertEqual(parse('bad JSON','E1'),[])
        for p in build().values():
            self.assertEqual([len(p[k]) for k in sorted(p)],[3,3,3,9,12])
    def test_alias(self):
        self.assertEqual(canon('KV cache'),canon('KV-кэш'))
        self.assertEqual(canon('самовнимание'),canon('Self-Attention'))
        self.assertNotEqual(canon('ResNet'),canon('ResNeXt'))
    def test_reject(self):
        x={'answer':'ReLU','q':'test'}
        vs={query(x):[1,0]}
        pool=[dict(text=v) for v in ['ReLU','Rectified Linear Unit','Tanh','Гиперболический тангенс']]
        vs.update({term(c['text']):[1,0] for c in pool})
        self.assertEqual(rank(pool,x,vs,True)['selected'],['Tanh'])
    def test_scores(self):
        rows,s=evaluate(BASE/'review.json')
        self.assertEqual(len(rows),60)
        self.assertEqual(s,read('summary.json'))
        for r in rows:self.assertEqual(len(r['grades']),3)
        for m,v in s.items():
            self.assertEqual(sum(v[k] for k in 'PWKU'),36)
            self.assertEqual(sum(v['full_win_tie_loss']),12)
    def test_blind(self):
        html=(BASE/'run/blind.html').read_text()
        self.assertNotIn('data-g="P" class="active"',html)
        self.assertNotIn('"grade":',html)
        self.assertNotIn('"origin":',html)
        self.assertEqual(html.count('<section data-j='),len(read('candidates.json')))
if __name__=='__main__':unittest.main()
