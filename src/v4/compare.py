"""Create anonymous review material in the same order as review.html."""
from publish import blind
from validate import inputs,verify
import json
from pathlib import Path
if __name__=='__main__':
    data=inputs();run=verify(data)
    blind(run)
    by_page={(r['lecture'][1:],r['page']):r for r in data['test']}
    key=json.loads(Path('blind_key.json').read_text())
    for i,k in enumerate(key):
        row=by_page[(k['course'].split()[-1],k['page'])]
        print(i,k['question'], '|',' / '.join(k['options']),'|',row['topic'],row['quote'])
