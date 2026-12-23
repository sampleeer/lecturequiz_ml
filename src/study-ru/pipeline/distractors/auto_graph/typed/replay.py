"""Offline replay of both classifiers and all methods using the frozen generator pool."""
from pathlib import Path
import sys,subprocess
here=Path(__file__).resolve().parent
for cmd in ['relations.py --replay','typed_graph.py','named.py --replay','combine.py',
            'guard.py','evaluate_typed.py','dashboard.py','-m unittest test_typed']:
    subprocess.run([sys.executable,*cmd.split()],cwd=here,check=True)
