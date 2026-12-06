"""Generate the benchmark table from portable records; next read benchmarks/README.md."""
import argparse
from pathlib import Path
from agentic_model_editing.benchmark_records import render

ROOT = Path(__file__).resolve().parents[1]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--records', type=Path, default=ROOT/'results/benchmarks')
    parser.add_argument('--out', type=Path, default=ROOT/'benchmarks/table.md')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args(argv)
    text = '# Built-in search benchmarks\n\n' + render(args.records)
    if args.check:
        if not args.out.exists() or args.out.read_text() != text:
            print('Stale benchmark table')
            return 1
    else:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
