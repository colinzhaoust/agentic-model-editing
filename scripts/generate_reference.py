"""Generate or verify the public API reference; next read docs/reference.md."""
import argparse
import sys
from pathlib import Path
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'src'))
from agentic_model_editing.reference import reference_document
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--check', action='store_true')
args = parser.parse_args()
path = root/'docs/reference.md'
text = reference_document()
if args.check:
    if not path.exists() or path.read_text() != text:
        raise SystemExit('Stale docs/reference.md; run python scripts/generate_reference.py')
else:
    path.write_text(text)
