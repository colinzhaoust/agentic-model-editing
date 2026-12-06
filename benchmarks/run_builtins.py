"""Run built-in searches on a verified manifest; next read benchmarks/README.md."""
import argparse
import hashlib
import json
from pathlib import Path
import time
from agentic_model_editing import run
from agentic_model_editing.manifest import load_problem
from agentic_model_editing.policy import load_policy
from agentic_model_editing.records import scrub, require_portable
from agentic_model_editing.registry import model_spec
from agentic_model_editing.benchmark_records import summary_record
from agentic_model_editing.runner import code_hash
from agentic_model_editing.benchmark_records import render


def controller_spec(value):
    """Load fixed policies before execution so relative arrays resolve correctly."""
    if value.startswith('fixed:'):
        policy = load_policy(value.partition(':')[2])
        digest = hashlib.sha256(json.dumps(policy, sort_keys=True).encode()).hexdigest()[:12]
        return {'name':'fixed', 'args':{'policy':policy}}, 'fixed-' + digest
    if value not in ('null','grid.steer','grid.route','grid.openings'):
        raise ValueError('controllers must be null, grid.steer, grid.route, grid.openings or fixed:POLICY')
    return {'name':value, 'args':{}}, value


def exercised(record, grader):
    """Credit tools actually invoked, including rejected candidates and training reads, and the problem's grader."""
    names = {record['components']['controller']['name'], 'paired.three_number'} | ({grader} if grader else set())
    def walk(value):
        if isinstance(value, dict):
            if 'tool' in value:
                names.add(value['tool'])
            if 'route' in value:
                names.add('route')
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)
    walk(record['policy'])
    return names, walk


def one_run(config, label, problem_name, grader=None):
    """Persist a full public result or an explicit execution refusal."""
    started = time.monotonic()
    try:
        record = run(config)
        names, walk = exercised(record, grader)
        trajectory = Path(config['out'])/'trajectory.jsonl'
        if trajectory.exists():
            for line in trajectory.read_text().splitlines():
                event = json.loads(line)
                if isinstance(event.get('result'), dict) and 'error' in event['result']:
                    continue
                walk(event)
                if event.get('action') == 'call':
                    names.add(event['args']['name'])
        record['components_exercised'] = sorted(names)
    except Exception as exc:
        record = dict(model_name=config['subject'].get('model_name', 'unnamed'), config=config,
                      code_version=code_hash(), error=type(exc).__name__ + ': ' + str(exc),
                      components_exercised=[config['controller']['name']])
    record['benchmark'] = dict(problem=problem_name, controller=label, elapsed_seconds=time.monotonic()-started,
                               evidence='synthetic' if config['subject']['backend']=='fake' else 'local model')
    record = scrub(record)
    require_portable(record)
    return record


def build_parser():
    """The command line of this script; benchmarks/README.md shows one command per published row."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--problem-file', required=True)
    parser.add_argument('--model', required=True)
    parser.add_argument('--model-name', required=True)
    parser.add_argument('--dtype', default='bfloat16')
    parser.add_argument('--device', default='cuda')
    parser.add_argument('--budget', type=int, default=25)
    parser.add_argument('--seeds', type=int, nargs='+', default=[7])
    parser.add_argument('--controllers', default='null,grid.steer,grid.route')
    parser.add_argument('--limit', type=int)
    parser.add_argument('--date', default='10 Nov 2026')
    parser.add_argument('--batch-size', type=int, help='hf backend: prompts per internal batch')
    parser.add_argument('--all-baselines', action='store_true', help='also score every prompt baseline on the sealed questions')
    parser.add_argument('--out', required=True)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    problem = load_problem(args.problem_file)  # Hash checks precede all model loading.
    problem_hash = hashlib.sha256(Path(args.problem_file).read_bytes()).hexdigest()
    subject = dict(model_spec(args.model), model_name=args.model_name)
    if subject['backend'] == 'hf':
        subject.update(dtype=args.dtype, device=args.device, chat_template_args={'date_string':args.date}, decoding={'do_sample':False})
        if args.batch_size is not None:
            subject['batch_size'] = args.batch_size
    out = Path(args.out)
    records = out/'results/benchmarks'; records.mkdir(parents=True, exist_ok=True)
    table = out/'benchmarks/table.md'; table.parent.mkdir(parents=True, exist_ok=True)
    failures = 0
    for selected in dict.fromkeys(args.controllers.split(',')):
        controller, label = controller_spec(selected)
        for seed in dict.fromkeys(args.seeds):
            # The problem file's own hash is part of the name, so a variant (other openings, other baselines)
            # never shares a run folder name with the original.
            identity = json.dumps([args.model_name, problem.manifest['name'], problem.data_card['revision'], problem_hash, label, seed, args.limit, args.budget])
            stem = label + '-seed' + str(seed) + '-' + hashlib.sha256(identity.encode()).hexdigest()[:12]
            config = dict(problem={'file':args.problem_file}, subject=subject, controller=controller,
                          referee='paired.three_number', budget=args.budget, seed=seed, out=str(out/'runs'/stem))
            if args.limit is not None:
                config['limit'] = args.limit
            if args.all_baselines:
                config['all_baselines'] = True
            record = one_run(config, label, problem.manifest['name'], problem.manifest['grader'])
            (records/(stem+'.json')).write_text(json.dumps(summary_record(record), indent=2, sort_keys=True, allow_nan=False)+'\n')
            table.write_text('# Built-in search benchmarks\n\n' + render(records))
            failures += bool(record.get('error'))
            print(label + ' seed ' + str(seed) + ': ' + ('execution refused' if record.get('error') else 'claim ' + str(record['verdict']['claim']).lower()))
    return int(bool(failures))


if __name__ == '__main__':
    raise SystemExit(main())
