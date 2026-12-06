"""Render the tour's source pieces and measured output; next read examples/tour.py."""
import argparse
import inspect
from pathlib import Path
import sys
import tempfile
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'src'), str(ROOT)]
from examples import tour


def render():
    """Keep the printed transcript coupled to the exact executable steps."""
    with tempfile.TemporaryDirectory() as directory:
        outputs = tour.tour(directory)
    lines = ['# A short tour', '',
             'This script uses a small deterministic model so you can see a complete experiment on a laptop, without downloads.',
             'An edit repairs a planted defect; the same edit then harms an already-correct problem. Each step prints at most three lines.', '',
             'From the repository root, with the package installed or `PYTHONPATH=src:.`:', '',
             '```console', '# tested', 'python -m examples.tour', '```', '',
             'Pass `--out tour-results` to retain the result, trajectory and resume records. `ame report tour-results/habit` prints the full report.', '',
             'The pieces below run in order with one shared `state` dictionary. They are copied from',
             '[examples/tour.py](../examples/tour.py); its imports and `tour()` driver supply the surrounding context.',
             'The documentation test executes the complete script and compares every output block.',
             'Displayed state digests round floats to 10 significant digits and omit process-specific callable addresses. The script separately asserts restoration of the full backend fingerprint, including those addresses.', '']
    for function, output in zip(tour.STEPS, outputs):
        lines += ['## ' + function.__name__.replace('_',' ').capitalize(), '',
                  '```python', '# tour-tested: executed in sequence by the tour test',
                  inspect.getsource(function).rstrip(), '```', '', '```text', output.rstrip(), '```', '']
    return '\n'.join(lines)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args(argv)
    path=ROOT/'docs/tour.md'
    text=render()
    if args.check:
        if not path.exists() or path.read_text()!=text:
            print('Stale tour: docs/tour.md')
            return 1
    else:
        path.write_text(text)
    return 0


if __name__=='__main__':
    raise SystemExit(main())
