import json,unittest,re
from pathlib import Path
from engine import Search,extract

class Quiz(unittest.TestCase):
    def test_search(self):
        for mode in ('word','char'):
            self.assertEqual(Search(['','архитектура ResNet','градиентный спуск'],mode).rank('ResNet')[0],1)
    def test_extraction(self):
        pages=json.loads(Path('corpus.json').read_text())
        items=extract(pages)
        self.assertTrue(items)
        for l,p,q,options,s,_ in items:
            self.assertIn(s,pages[l][p-1].replace('Название данного слайда',''))
            self.assertIn(s,q.replace('____',options[0]))
            self.assertEqual(len(set(w.lower() for w in options)),4)
            self.assertNotIn(options[0].lower(),q.lower())
    def test_bank(self):
        text=Path('quiz.html').read_text()
        topics,files,bank=json.loads(re.search(r'const \[topics,files,bank\]=(.*);',text)[1])
        self.assertEqual(len(topics),len(files))
        self.assertEqual(set(r[0] for r in bank),set(range(11)))
        self.assertEqual(len(set(r[2] for r in bank)),len(bank))
        for l,p,q,options,why,k in bank:
            self.assertTrue(why.strip())
            self.assertEqual(len(set(options)),4)
            self.assertTrue(p>=1)
if __name__=='__main__':unittest.main()
