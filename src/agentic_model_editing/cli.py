"""The argparse command line. Exit 0 success, 1 invalid run/check, 2 usage error.

Next read reference.py for the public interface.
"""
import argparse
import importlib.util
import json
import re
import sys
import tempfile
from pathlib import Path
from string import Template
from .registry import COMPONENTS, DISCOVERY, discover, get, ENV_PREFIX, ENTRY_POINT_GROUP, plugin_warnings
from .stats import validate_result, paired_interval, mean_score
from .runner import run, make_subject
from .display import ARMS, human, number, policy_summary, path_label, source_location, component_metadata, first_sentence
from .records import scrub


def dump(value):
    """Print finite JSON with stable ordering and indentation."""
    print(json.dumps(value, indent=2, sort_keys=True, allow_nan=False))


def load_record(directory):
    """Read a saved result and refuse malformed or inconsistent data."""
    from .leaf_store import read_record
    record = read_record(directory)      # per-item leaves, from a record of any schema version
    errors = validate_result(record)
    if errors:
        raise ValueError('refusing to report invalid result: ' + '; '.join(errors))
    return record


def table(record, label=None):
    """Explain provenance, policy, arm scores, cases and claim refusals."""
    verdict = record['verdict']
    components = record['components']
    header = ' | '.join(f"{kind}: {components[kind]['name']} {components[kind]['version']}" for kind in ('problem', 'controller', 'referee'))
    lines = ['arm          score   edit - arm [95% interval]']
    for name in ARMS:
        value = verdict['means'][name]
        score = 'n/a' if value is None else number(value)
        comparison = verdict['comparisons'].get(name)
        difference = '--'
        if comparison:
            if comparison.get('interval') is None:
                difference = 'unavailable: ' + comparison.get('reason', 'no placebo')
            else:
                lo, hi = comparison['interval']
                difference = f"{number(comparison['difference'], signed=True)} [{number(lo, signed=True)}, {number(hi, signed=True)}]"
        lines.append(f'{name:12} {score:>5}   {difference}')
    for case, means in sorted(verdict.get('per_case', {}).items()):
        lines.append('case ' + case + ': ' + ', '.join(f'{k}={number(means[k])}' if means[k] is not None else f'{k}=absent' for k in ARMS))
    for key, value in sorted(verdict.items()):
        if key not in ('means', 'comparisons', 'per_case', 'claim', 'claim_refused', 'n_items', 'n_groups', 'min_groups'):
            lines.append(key + ': ' + human(value))
    if label:
        lines.append(label)
    claim = 'yes' if verdict['claim'] else 'no — ' + '; '.join(verdict['claim_refused'])
    lines += [header, f"subject: {record['subject']['name']} | budget: {record['budget']} | seed: {record['seed']}",
              'policy: ' + policy_summary(record['policy'])]
    lines.append(f"claim: {claim} | passes: controller {record['passes']['controller']}, referee {record['passes']['referee']}")
    return '\n'.join(lines + baseline_table(record))


def baseline_table(record):
    """The optional block of every prompt baseline on the sealed questions, under a heading that keeps it out of the claim."""
    block = record.get('all_baselines')
    if not block:
        return []
    lines = ['', 'Every prompt baseline on the sealed questions (not part of the claim):',
             'baseline     score   edit - baseline [95% interval]']
    for name, row in block['baselines'].items():
        lo, hi = row['interval']
        lines.append(f"{name:12} {number(row['mean']):>5}   {number(row['difference'], signed=True)} "
                     f"[{number(lo, signed=True)}, {number(hi, signed=True)}]" + ('   chosen on dev' if row['chosen_on_dev'] else ''))
    return lines


def show_config(record, directory, expanded):
    """Locate the stored config; expand it only when explicitly requested."""
    path = Path(directory)
    path = path if path.is_file() else path/'result.json'
    if expanded:
        print('Resolved config:')
        print(human(scrub(record['config'])))
    else:
        print('Resolved config stored in: ' + path_label(path) + ' (config)')


def new_component(kind, name, directory):
    """Write a commented plugin template and its checker test."""
    if not re.fullmatch(r'[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)*', name):
        raise ValueError('name must use lowercase words separated by optional dots, such as my.tool or fixed')
    target = Path(directory)
    target.mkdir(parents=True, exist_ok=True)
    stem = name.replace('.', '_')
    files = [target/f'{stem}.py', target/f'test_{stem}.py']
    if any(p.exists() for p in files):
        raise ValueError('template destination already exists; choose another name or directory')
    templates = Path(__file__).parent/'templates'
    for path, template in zip(files, (kind, 'test')):
        path.write_text(Template((templates/f'{template}.txt').read_text()).substitute(NAME=name, KIND=kind, FILE=stem))
    return files


def scaffold_report(manifest):
    """Say how many groups each split got and warn when confirm is below the referee floor."""
    from .manifest import read_jsonl
    spec = json.loads(Path(manifest).read_text())
    floor = get('paired.three_number').schema['properties']['min_groups']['default']
    groups = {split: len({row['group'] for row in read_jsonl(Path(manifest).parent/name)}) for split, name in spec['splits'].items()}
    print('groups per split: ' + ', '.join(f'{split} {groups[split]}' for split in ('practice', 'dev', 'confirm')) +
          f'; the referee needs at least {floor} confirm groups to claim, and 100 or more give stable intervals')
    if groups['confirm'] < floor:
        print(f"warning: confirm has {groups['confirm']} groups, below the referee floor of {floor}: ame check will fail and "
              'ame run will refuse this problem, except as a trial with --limit N, which cannot claim. Add confirm groups before a full run.',
              file=sys.stderr)


def parser():
    """Build the documented command line with common plugin and debug flags."""
    p = argparse.ArgumentParser(prog='ame', description='Reversible model edits with paired controls')
    p.add_argument('--debug', action='store_true', help='show tracebacks')
    p.add_argument('--plugin', action='append', default=[], help='load a plugin file or module')
    sub = p.add_subparsers(dest='command', required=True)
    from .harness.cli import add_arguments
    add_arguments(sub)
    descriptions = dict(quickstart='Run four toy experiments and remove their temporary output.',
                        list='List registered components, each with the first sentence of its summary.', describe='Show a component card or API reference.',
                        new='Write a commented plugin and its checker test.', check='Check one or more components or plugins.',
                        run='Validate a config and run one experiment.', report='Validate and explain saved results.',
                        schema='Print tool schemas for function calling.', serve='Control an experiment over JSON lines.',
                        score='Score external JSONL replies.', doctor='Inspect plugins or check a local model without downloads.')
    commands = {}
    for name, description in descriptions.items():
        cmd = sub.add_parser(name, help=description, description=description)
        cmd.add_argument('--plugin', action='append', default=argparse.SUPPRESS, help='load a plugin file or module (repeatable)')
        cmd.add_argument('--debug', action='store_true', default=argparse.SUPPRESS, help='show tracebacks')
        commands[name] = cmd
    commands['list'].add_argument('category', nargs='?', choices=('tools','problems','referees','controllers','graders','transforms','backends'), help='optional component category')
    for name in ('list', 'describe', 'run', 'report', 'doctor', 'score'):
        commands[name].add_argument('--json', action='store_true', help='print machine-readable JSON')
    commands['describe'].add_argument('name', help='component name, subject, session, problem, policy, result, config or param')
    commands['new'].add_argument('kind', choices=('tool','problem','referee','controller','grader','backend'), help='component kind')
    commands['new'].add_argument('name', nargs='?', default='local.data', help='lowercase component name; dots may separate words')
    commands['new'].add_argument('--dir', default='.', help='destination for the plugin and its test')
    commands['new'].add_argument('--from-jsonl', help='write a verified data manifest from existing JSONL')
    commands['doctor'].add_argument('--out', help='write the JSON model-check record')
    check = commands['check']
    check.add_argument('targets', nargs='*', help='component names, plugin files or modules')
    check.add_argument('--all', action='store_true', help='check all discovered components')
    check.add_argument('--strict', action='store_true', help='treat warnings as failures')
    check.add_argument('--backend', default='fake', help='fake or hf:LOCAL_MODEL')
    for name in ('check', 'doctor'):
        commands[name].add_argument('--dtype', default='float32', help='model precision, e.g. bfloat16')
        commands[name].add_argument('--device', default='cpu', help='cpu, cuda or auto')
    for name in ('run', 'serve'):
        commands[name].add_argument('config', nargs='?', help='JSON experiment config; defaults to the toy problem')
        commands[name].add_argument('--out', help='result directory (default ./ame-runs/UTC-problem-controller)')
        commands[name].add_argument('--seed', type=json.loads, help='integer random seed')
        commands[name].add_argument('--budget', type=json.loads, help='integer controller pass budget, or null')
        commands[name].add_argument('--force', action='store_true', help='replace an existing result')
    for name in ('run', 'report'):
        commands[name].add_argument('--show-config', action='store_true', help='print the resolved config after the verdict')
    add_run_flags(commands['run'])
    commands['score'].add_argument('file')
    commands['score'].add_argument('--problem')
    commands['score'].add_argument('--problem-file')
    commands['score'].add_argument('--seed', type=int, default=0)
    commands['run'].add_argument('--policy', help='policy JSON or a JSON file; shorthand for controller fixed')
    commands['report'].add_argument('directory', help='run directory or result.json')
    commands['report'].add_argument('--compare', help='second run; require compatible data, subject, budget and versions')
    commands['schema'].add_argument('kind', choices=['tools'], help='schema collection')
    commands['schema'].add_argument('--problem', help='problem name for the public tool schema view')
    commands['doctor'].add_argument('--model-name', help='public model identifier for records')
    commands['doctor'].add_argument('--model', help='local model path or cached model id')
    commands['doctor'].add_argument('--allow-download', action='store_true', help='allow model downloads explicitly')
    return p


def component_card(component):
    """Render readable metadata and a copyable call example."""
    row = component_metadata(component)
    lines = [f"{component.name} ({component.category}) {component.version}", row['description'],
             'parameter | type | default | bounds | help']
    for name, spec in component.schema['properties'].items():
        lines.append(f"{name} | {spec.get('type', 'union')} | {human(spec.get('default', '(required)'))} | "
                     f"{spec.get('minimum', '')}..{spec.get('maximum', '')} | {spec.get('description', '')}")
    from .checks import example_args
    if component.category == 'tool':
        lines += ['backends: ' + ', '.join(component.backends), 'placebo: ' + str(row['placebo'] or component.placebo_note)]
        example = {'tool': component.name, 'args': example_args(component)}
    else:
        example = {component.category: {'name': component.name, 'args': example_args(component)}}
    # Plain JSON, not the shortened display form: the line must work when copied.
    lines += ['defined at: ' + source_location(component), 'example: ' + json.dumps(example, sort_keys=True)]
    return '\n'.join(lines)


def compare_records(a, b):
    """Refuse incompatible runs, then pair edited scores by confirm item id."""
    for kind in ('problem', 'referee'):
        ac, bc = a['components'][kind], b['components'][kind]
        if ac['name'] != bc['name'] or ac['version'].split('-')[0] != bc['version'].split('-')[0]:
            raise ValueError(f'cannot compare: {kind} name or result-comparability version N differs')
    for key in ('data_sha256', 'subject', 'budget', 'score'):
        if a[key] != b[key]:
            raise ValueError(f'cannot compare: {key} differs')
    left, right = a['edited'], b['edited']
    lookup = dict(zip(right['ids'], right['scores']))
    if set(left['ids']) != set(lookup):
        raise ValueError('cannot compare: confirm item ids differ')
    other = [lookup[i] for i in left['ids']]
    return dict(difference=mean_score(left['scores'], left['cases'], a['score'])-mean_score(other, left['cases'], a['score']),
                interval=paired_interval(left['scores'], other, left['groups'], a['seed'], cases=left['cases'], mode=a['score']))


def add_run_flags(command):
    """Expose component selection and typed arguments without requiring a config."""
    group = command.add_mutually_exclusive_group()
    group.add_argument('--problem')
    group.add_argument('--problem-file')
    for name in ('controller', 'referee', 'model', 'model-name', 'dtype', 'device'):
        command.add_argument('--' + name)
    command.add_argument('--limit', type=int, help='first N groups per split; trial runs cannot claim')
    command.add_argument('--batch-size', type=int, help='hf backend: prompts per internal batch (default 16); lower it for long replies')
    command.add_argument('--date', metavar='TEXT',
                         help='hf backend: the chat-template argument date_string for the whole run, e.g. "10 Nov 2026"; '
                              'some templates write today\'s date into the prompt, and the date moves results')
    command.add_argument('--all-baselines', action='store_true',
                         help='also score every prompt baseline on the sealed questions; reported beside the verdict, never part of the claim')
    for short, name in (('P', 'problem_args'), ('C', 'controller_args'), ('R', 'referee_args'), ('S', 'subject_args')):
        command.add_argument('-' + short, dest=name, action='append', default=[], metavar='key=value',
                             help=name.split('_')[0] + ' argument; the value is JSON, or a plain string (repeatable)')


def key_values(values):
    """Parse JSON values, falling back to literal strings."""
    result = {}
    for value in values:
        if '=' not in value or not value.split('=', 1)[0]:
            raise ValueError('expected key=value: ' + value)
        key, text = value.split('=', 1)
        try:
            result[key] = json.loads(text)
        except ValueError:
            result[key] = text
    return result


def json_argument(value, flag, policy=False):
    """Read inline JSON, or the JSON file at a path; a policy file may use $file references."""
    wanted = f'{flag}: expected JSON or a path to a JSON file'
    try:
        if value.lstrip()[:1] in ('[', '{'):
            return json.loads(value)
        if not Path(value).is_file():
            raise ValueError(f'{wanted}; {value!r} is neither')
        if policy:
            from .policy import load_policy
            return load_policy(value)
        return json.loads(Path(value).read_text())
    except json.JSONDecodeError as exc:
        raise ValueError(f'{wanted}; {exc}') from exc


def command_config(args):
    """Read JSON config and apply explicit command-line overrides."""
    config = json.loads(Path(args.config).read_text()) if args.config else {}
    for key in ('out', 'seed', 'budget', 'limit'):
        if getattr(args, key, None) is not None:
            config[key] = getattr(args, key)
    config['plugins'] = config.get('plugins', []) + args.plugin
    config['force'] = args.force
    for key in ('problem', 'controller', 'referee'):
        if getattr(args, key, None):
            config[key] = getattr(args, key)
    if getattr(args, 'problem_file', None):
        config['problem'] = {'file': args.problem_file}
    defaults = dict(problem='toy.habit', controller='grid.steer', referee='paired.three_number')
    for key in defaults:
        values = key_values(getattr(args, key + '_args', []))
        if values:
            spec = config.get(key, defaults[key])
            spec = {'name': spec, 'args': {}} if isinstance(spec, str) else dict(spec)
            if 'file' in spec:
                raise ValueError('-P arguments require a registered problem; edit the manifest instead')
            spec['args'] = dict(spec.get('args', {}), **values)
            config[key] = spec
    subject = dict(config.get('subject', {'backend': 'fake'}))
    if getattr(args, 'model', None):
        from .registry import model_spec
        subject = model_spec(args.model)
    subject.update(key_values(getattr(args, 'subject_args', [])))
    for key in ('dtype', 'device', 'model_name'):
        if getattr(args, key, None):
            subject[key] = getattr(args, key)
    if getattr(args, 'batch_size', None) is not None:
        subject['batch_size'] = args.batch_size
    if getattr(args, 'date', None) is not None:     # beside any other template argument given with -S or in the config
        subject['chat_template_args'] = dict(subject.get('chat_template_args') or {}, date_string=args.date)
    config['subject'] = subject
    if getattr(args, 'all_baselines', False):
        config['all_baselines'] = True
    if getattr(args, 'policy', None):
        config['controller'] = {'name': 'fixed', 'args': {'policy': json_argument(args.policy, '--policy', policy=True)}}
    return config


def command_check(args):
    """Run several checker targets and summarize pass, failure and warning counts."""
    from .checks import check_tool, check_problem, check_referee, check_controller, check_grader, check_transform, check_backend
    if args.all == bool(args.targets):
        raise ValueError('choose components/files or --all')
    components = list(COMPONENTS.values()) if args.all else []
    for target in args.targets:
        if target in COMPONENTS:
            components.append(get(target))
        elif target.endswith('.json'):
            from .manifest import file_component
            components.append(file_component(target))
        else:
            info = discover([target])[target]
            if not info['ok']:
                raise ValueError(f"{info['file']}:{info['line']}: {info['error']}")
            components.extend(get(n) for n in info['components'])
    from .registry import model_spec
    spec = model_spec(args.backend)
    if 'model' in spec and spec['backend'] == 'hf':
        spec.update(dtype=args.dtype, device=args.device)
    subject = make_subject(spec, 0, None)
    dispatch = dict(tool=check_tool, problem=check_problem, referee=check_referee, controller=check_controller, grader=check_grader, transform=check_transform, backend=check_backend)
    counts = dict(PASS=0, FAIL=0, WARN=0)
    try:
        for c in components:
            result = dispatch[c.category](c, **({'subject': subject} if c.category in ('tool', 'controller', 'problem') or (c.category == 'backend' and c.name == subject.backend) else {}))
            for check in result.checks:
                counts[check['status']] += 1
                print(f"{check['status']} {c.name}: {check['message']}")
        print(f"Summary: {counts['PASS']} passed, {counts['FAIL']} failed, {counts['WARN']} warned")
        return 1 if not counts['PASS'] or counts['FAIL'] or (args.strict and counts['WARN']) else 0
    finally:
        if hasattr(subject, 'close'):
            subject.close()


def command_doctor(args):
    """Report the environment and plugins, and measure a local model when one is given."""
    from . import __version__
    from .doctor import doctor, environment_lines, missing_folder
    if args.model and missing_folder(args.model):
        raise ValueError(f'no such folder: {args.model}')
    checks = doctor(args.model, args.dtype, args.device, args.allow_download) if args.model else []
    failed = any(not v['ok'] for v in DISCOVERY.values()) or any(c['status'] == 'FAIL' for c in checks)
    from .doctor import check_record
    result = check_record(args.model, args.dtype, checks, __version__, args.model_name)
    result['plugins'] = scrub(DISCOVERY)
    if args.out:
        from .checkpoint import atomic_json
        atomic_json(args.out, result)
    if args.json:
        dump(result)
    else:
        print('Environment: framework ' + __version__)
        print('\n'.join(environment_lines(result['library_versions'], bool(DISCOVERY))))
        for source, info in scrub(DISCOVERY).items():
            print(('PASS ' if info['ok'] else 'FAIL ') + source + ': ' + (str(info.get('components')) if info['ok'] else f"{info['file']}:{info['line']}: {info['error']}"))
        if checks:
            print('Model checks:')
        for check in checks:
            value = ('unchanged' if check['status'] == 'PASS' else 'changed') if check['name'].endswith(' fingerprint') else human(scrub(check['value']))
            print(f"{check['status']} {check['name']}: {value}")
    return 1 if failed else 0


def main(argv=None):
    """Dispatch command-line arguments and return a process exit code."""
    args = parser().parse_args(argv)
    reported = ''
    try:
        discover(args.plugin)
        if args.command in ('agent', 'session'):
            from .harness.cli import main as harness_main
            from .records import protect_credentials
            with protect_credentials(getattr(args, 'api_key_env', None)):
                return harness_main(args)
        if args.command == 'quickstart':
            with tempfile.TemporaryDirectory(prefix='ame-quickstart-') as tmp:
                for i, (problem, controller) in enumerate([('toy.habit', 'grid.steer'), ('toy.habit', 'grid.route'), ('toy.clean', 'null'), ('toy.clean', 'grid.steer')]):
                    record = run(problem=problem, controller=controller, out=str(Path(tmp)/str(i)))
                    print(f'\n{problem} / {controller}\n{table(record)}')
            print('\nTry: ame new tool my.tool')
            print('Inspect: ame describe steer.add_direction')
            print('Read: docs/quickstart.md')
        elif args.command == 'list':
            rows = [component_metadata(c) for c in COMPONENTS.values() if not args.category or c.category == args.category[:-1]]
            if args.json:
                dump(rows)
            else:
                for row in rows:
                    print(f"{row['category']:10} {row['name']:28} {row['version']} {first_sentence(row['description'])}")
        elif args.command == 'describe':
            from .reference import reference_section, SECTIONS
            if args.name in SECTIONS:
                value = reference_section(args.name)
                dump({'reference': value}) if args.json else print(value)
            else:
                dump(component_metadata(get(args.name))) if args.json else print(component_card(get(args.name)))
        elif args.command == 'new' and args.from_jsonl:
            if args.kind != 'problem':
                raise ValueError('--from-jsonl requires new problem')
            from .manifest import scaffold_jsonl
            manifest = scaffold_jsonl(args.from_jsonl, args.dir, args.name)
            print(path_label(manifest))
            scaffold_report(manifest)
        elif args.command == 'new':
            for path in new_component(args.kind, args.name, args.dir):
                print(path_label(path))
        elif args.command == 'check':
            return command_check(args)
        elif args.command == 'run':
            config = command_config(args)
            from .runner import prepare, execute
            context = prepare(config)
            result = execute(context)
            if args.json:
                dump(result)
            else:
                print(table(result))
                show_config(result, context['out'], args.show_config)
                print('Result: ' + path_label(context['out']/'result.json'))
        elif args.command == 'score':
            from .manifest import load_problem, score_replies
            if bool(args.problem) == bool(args.problem_file):
                raise ValueError('choose --problem or --problem-file')
            problem = load_problem(args.problem_file) if args.problem_file else get(args.problem, 'problem').call()
            scores = score_replies(args.file, problem, args.seed)
            dump(scores) if args.json else print(human(scores))
        elif args.command == 'report':
            a = load_record(args.directory)
            if args.compare:
                b = load_record(args.compare)
                comparison = compare_records(a, b)
                if args.json:
                    dump(dict(A=a, B=b, comparison=comparison))
                else:
                    print(table(a, 'Run A: ' + path_label(args.directory)))
                    show_config(a, args.directory, args.show_config)
                    print(table(b, 'Run B: ' + path_label(args.compare)))
                    show_config(b, args.compare, args.show_config)
                    print(f"edit(A) - edit(B): {number(comparison['difference'], signed=True)} {human(comparison['interval'])}")
            elif args.json:
                dump(a)
            else:
                print(table(a))
                show_config(a, args.directory, args.show_config)
        elif args.command == 'schema':
            from .session import Session
            p = get(args.problem or 'toy.habit', 'problem').call()
            s = Session(make_subject({'backend': 'fake'}, 0, 25), p)
            dump(s.tool_schemas())
        elif args.command == 'serve':
            from .serve import serve
            return serve(command_config(args))
        elif args.command == 'doctor':
            return command_doctor(args)
        return 0
    except BrokenPipeError:
        return 0
    except Exception as exc:
        if args.debug and args.command not in ('agent', 'session'):
            raise
        from .harness.clients import Redactor
        message = reported = Redactor(getattr(args, 'api_key_env', None))(f'error: {exc}')
        print(scrub(message) if args.command in ('agent', 'session') else message, file=sys.stderr)
        return 1
    finally:
        plugin_warnings(reported)


if __name__ == "__main__":   # also runnable as python -m agentic_model_editing.cli
    raise SystemExit(main())
