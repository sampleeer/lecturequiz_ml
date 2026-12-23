"""Descriptive contrasts. Do not treat repeated versions of a page as independent trials."""
from analyze import rows, getlog, summary, MODELS, ROOT, binary, write
from collections import Counter

def details(items):
    result={}
    for m in MODELS:
        result[m]=dict(
            supported=binary([(r[m]['labels'][0]=='A',r['reference']['key']) for r in items]),
            solver_only=binary([(r[m]['stable_key'],r['reference']['unique']) for r in items]),
            option_only=binary([(r[m]['four_ok'],r['reference']['unique']) for r in items]),
            passed=[r['version'] for r in items if r[m]['judge_ok']],
            unique_passed=[r['version'] for r in items if r[m]['judge_ok'] and r['reference']['unique']],
            ready_passed=[r['version'] for r in items if r[m]['judge_ok'] and r['reference']['ready']])
    for target in ['unique','ready']:
        def event(r):
            a,b=(r[m]['judge_ok'] for m in MODELS)
            if a==b:return 'same'
            return 'better' if b==r['reference'][target] else 'worse'
        result[target]=dict(Counter(event(r) for r in items))
    return result

def analyze(records):
    rs=rows(records)
    checks=[d for r in records.values() for d in r['checks']]
    return dict(control=dict(n=len(checks),agreements=sum(d['same'] for d in checks),
               max_delta=max(d['delta'] for d in checks),inference_seconds=round(sum(r['seconds'] for r in records.values()),2)),
               generated=details([r for r in rs if r['route']!='rule']),rules=details([r for r in rs if r['route']=='rule']))

if __name__=='__main__':
    out=ROOT/'results'
    info=analyze(getlog(out/'gemma.jsonl'))
    write(out/'diagnostics.json',info)
    print(info['control'])
    for k in ('generated','rules'):
        print(k)
        for model in MODELS:print(model,info[k][model])
