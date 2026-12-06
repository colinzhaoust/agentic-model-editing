"""Write the compact benchmark record of a finished run folder, as run_builtins.py would; next read README.md.

    python benchmarks/summarise_run.py RUN_DIR --problem NAME --controller LABEL --evidence "local model" --out DIR

RUN_DIR holds the run's result.json and trajectory.jsonl. The record gets the same fields and the same component
walk as a fresh benchmark run; elapsed time is not known afterwards and is left out.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src')); sys.path.insert(0, str(ROOT/'benchmarks'))
from agentic_model_editing.benchmark_records import summary_record  # noqa: E402
from agentic_model_editing.leaf_store import read_record  # noqa: E402
from agentic_model_editing.records import require_portable, scrub  # noqa: E402
from run_builtins import exercised  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('run'); ap.add_argument('--problem', required=True); ap.add_argument('--controller', required=True)
    ap.add_argument('--evidence', default='local model'); ap.add_argument('--out', required=True)
    args = ap.parse_args(argv)
    run = Path(args.run)
    record = read_record(run)
    names, walk = exercised(record)
    with open(run/'trajectory.jsonl') as fh:
        for line in fh:
            event = json.loads(line)
            if isinstance(event.get('result'), dict) and 'error' in event['result']:
                continue
            walk(event)
            if event.get('action') == 'call':
                names.add(event['args']['name'])
    record['components_exercised'] = sorted(names)
    record['benchmark'] = dict(problem=args.problem, controller=args.controller, evidence=args.evidence,
                               elapsed_seconds=None)
    record = summary_record(scrub(record))
    require_portable(record)
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    name = f"{args.controller}-seed{record['seed']}-{record['model_name'].split('/')[-1].lower()}.json"
    (out/name).write_text(json.dumps(record, indent=2, sort_keys=True, allow_nan=False)+'\n')
    print(out/name)


if __name__ == '__main__':
    raise SystemExit(main())
