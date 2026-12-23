"""Conservative post-hoc check for variant spellings in a selected set."""
import re
from graph_auto import equivalent,fold
def duplicate(a,b,pages):
    if equivalent(a,b):return True
    for long,short in ((a,b),(b,a)):
        if len(short)<2 or len(long)<=len(short):continue
        pattern=r'(?<![\w+])'+re.escape(fold(long))+r'\s*\(\s*'+re.escape(fold(short))+r'\s*\)'
        if any(re.search(pattern,fold(s)) for s in pages):return True
    return False
def distinct(opts,pages):
    return not any(duplicate(a,b,pages) for n,a in enumerate(opts) for b in opts[:n])
