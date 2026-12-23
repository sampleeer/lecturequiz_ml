"""Exploratory analysis on the same saved probability vectors. Never change baseline votes."""
import json,zipfile,math
from pipeline import best
def sensitivity(items):
    votes={}
    for file in ('lecture_v5_compare.zip','lecture_v5_contrast.zip'):
        with zipfile.ZipFile(file) as z:votes.update(json.loads(z.read('votes.json')))
    group=[r for r in items if r['open'] and not r['errors']]
    def scoring(r,mode):
        if mode=='votes':return r
        transform=(lambda v:math.log(max(v,1e-6))) if mode=='log' else (lambda v:v)
        s=[sum(map(transform,a))/4 for a in zip(*votes[r['uid']]['p'])]
        j=r['correct']
        gap=s[j]-max(s[:j]+s[j+1:])
        return dict(r,passed=gap>0,score=gap)
    table={}
    for mode in ('votes','log','mean'):
        rated=[scoring(r,mode) for r in group]
        selected=best(rated)
        table[mode]=dict(passed=sum(r['passed'] for r in rated),correct=sum(r['passed'] and r['accepted'] for r in rated),
            selected=len(selected),approved=sum(r['accepted'] for r in selected))
    return table
