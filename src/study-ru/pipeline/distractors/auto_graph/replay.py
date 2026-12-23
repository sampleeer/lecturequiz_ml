"""Reproduce the two samples offline from stored completions and embeddings."""
from pathlib import Path
import subprocess,sys
D=Path(__file__).resolve().parent
for cmd in ['extract.py --replay','transfer.py --replay','graph_auto.py --mode rules',
            'compare_auto.py --replay','audit.py','view_auto.py','-m unittest test_auto']:
    subprocess.run([sys.executable,*cmd.split()],cwd=D,check=True)
