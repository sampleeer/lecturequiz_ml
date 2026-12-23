import json
from pathlib import Path
from publish import blind
from validate import inputs,verify
def save(grades):
    data=inputs();run=verify(data)
    blind(run)
    key=json.loads(Path('blind_key.json').read_text())
    assert len(key)==len(grades)
    results={}
    for i,r in enumerate(key):
        note=grades[i]
        assert note[0] in '+-'
        results[r['source_id']]=dict(q=r['question'],ok=note.startswith('+'),note=note[1:].strip())
    Path('assessment.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
    print({k:sum(r['ok'] for n,r in results.items() if n.startswith(k)) for k in ('before','after')})
