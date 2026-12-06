"""Make the src tree testable without installation, including from a clean copy."""
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT/'src'
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


def cli(*args, input=None, env=None, cwd=None):
    variables = dict(os.environ, PYTHONPATH=str(SRC), PYTHONDONTWRITEBYTECODE='1')
    if env:
        variables.update(env)
    return subprocess.run([sys.executable, '-m', 'agentic_model_editing', *map(str, args)],
                          cwd=cwd or ROOT, env=variables, input=input, text=True, capture_output=True)
