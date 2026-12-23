"""One editorial AI assessment, entered in the order printed by audit.py."""
from audit import *
reasons={'+':'Принято без правок','F':'Недостаточно оснований в источнике или ошибка в объяснении','A':'Нет единственного ответа','C':'Не хватает контекста','T':'Не совпадает тип ответа','L':'Язык или логика','P':'В вопросе уже есть ответ','D':'Плохие альтернативы','J':'Не разобрано'}
fixed="""
+T++ PCC+ +TTP F+CL +LTT TPTT TPTT PCCP ++TF PTTT AAFL C+C+ FTCT
TTP+ TF+T PCT+ PPTP TTT+ TT+T PPPF +F+P T+LC C+++ +F+F LFFL PTFF TPP+ A+FF CFTP TCTP
"""
opened="""
DFF A+J JAF AAA LJL ++A +DA FDJ FA+ AAA
+A+ AAA C+A +AA DDC LAA PF+ AAF AAA JFD
+D+ +LJ AAF J+L AJF CDD DDJ LJL FDJ CCC
"""
def classify(items):
    mapping=anonymize(items)
    for task,decisions,width in [('f',fixed,4),('o',opened,3)]:
        assert len(decisions.split())==30
        for n,s in enumerate(decisions.split(),1):
            assert len(s)==width,(n,s)
            for letter,verdict in zip('abcd',s):
                r=mapping[task+str(n)+letter]
                r.update(decision=verdict,note=reasons[verdict],accepted=verdict=='+')
                assert r['q'] or verdict=='J'
    asserts=read('review-lock.json')
    assert asserts==sha([[k,r['q'],r['options'],r['correct'],r['why'],r['quote']] for k,r in mapping.items()]),'Новые ответы потребуют новой оценки'
    return items
def summary(items):
    fixed=[r for r in items if not r['open']]
    opened=[r for r in items if r['open']]
    winners=best(opened)
    selected={r['uid'] for r in winners}
    for r in items:r['winner']=r['uid'] in selected
    def metrics(subset):
        return dict(total=len(subset),valid=sum(not r['errors'] for r in subset),passed=sum(r['passed'] for r in subset),
              accepted=sum(r['accepted'] for r in subset),both=sum(r['accepted'] and r['passed'] for r in subset))
    out={k:{m:metrics([r for r in group if r['model']==m]) for m in ['v4','prompt','q4','q8']} for k,group in
         [('fixed',fixed),('rl',[r for r in fixed if r['lecture'].startswith('r')]),('other',[r for r in fixed if not r['lecture'].startswith('r')])]}
    out['open']={m:metrics([r for r in opened if r['model']==m]) for m in ['q8-0','q8-1','q4-2']}
    out['open']['all']=metrics(opened)
    out['best']=metrics(winners)
    out['lectures']={}
    for lid in ('n1','n3','e1'):
        sub=[r for r in opened if r['lecture']==lid]
        out['lectures'][lid]=dict(pages=len(sub)//3,**metrics(best(sub)),any_good=len({r['id'] for r in sub if r['accepted']}),any_good_passed=len({r['id'] for r in sub if r['passed'] and r['accepted']}))
    out['rejected']=dict(Counter(r['decision'] for r in winners if not r['accepted']))
    return out
if __name__=='__main__':
    items=rows()
    if sys.argv[1:]==['lock']:
        mapping=anonymize(items)
        with Path('review-lock.json').open('x') as out:out.write(json.dumps(sha([[k,r['q'],r['options'],r['correct'],r['why'],r['quote']] for k,r in mapping.items()])))
    else:print(json.dumps(summary(classify(items)),ensure_ascii=False))
