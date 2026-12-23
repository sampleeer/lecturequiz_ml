"""Recompute the saved pilot without network, MLX or transformers."""
from pathlib import Path
import subprocess,sys
base=Path(__file__).resolve().parent
for cmd in ('experiment.py --replay','rank.py --replay','score.py','ablate.py','view.py','-m unittest test_distractors'):
    subprocess.run([sys.executable,*cmd.split()],cwd=base,check=True)
