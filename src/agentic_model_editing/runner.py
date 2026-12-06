"""Bind config, sealed controls, provenance and persistent results.

Next read reference.py for the public interface.
"""
import hashlib
import inspect
import json
import platform
import random
import copy
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path
from .registry import get, discover, COMPONENTS, DEFAULT_BACKEND, backend_spec
from .subject import PassMeter, _baseline_message
from .params import validate_args
from .problem_types import structural_errors
from .session import Session, evaluate_policy, problem_context
from .policy import placebo_policy
from .stats import Arm, paired_interval, validate_result
from .records import scrub, subject_identity, portable_fingerprint
from .leaf_store import SCHEMA_VERSION, pack_leaves, read_record

CONFIG_KEYS = ('problem', 'subject', 'controller', 'referee', 'budget', 'seed', 'out', 'plugins', 'protected_problem', 'force', 'max_items_per_pass', 'limit', 'all_baselines')
ALL_BASELINES_NOTE = ('Not part of the claim: every prompt baseline scored on the sealed questions, for the record. '
                      'The verdict compares the edit only with the baseline chosen on the development questions.')


def strict_keys(value, allowed, label):
    """Reject unknown object keys and list the supported names."""
    if not isinstance(value, dict):
        raise ValueError(f'{label} must be an object')
    unknown = set(value)-set(allowed)
    if unknown:
        raise ValueError(f'{label}: unknown keys {sorted(unknown)}; allowed: {", ".join(allowed)}')


def component_spec(value, category):
    """Resolve a string or name/args object to a component and arguments."""
    if category == 'problem' and isinstance(value, dict) and set(value) == {'file'}:
        from .manifest import file_component
        return file_component(value['file']), {}
    spec = {'name': value, 'args': {}} if isinstance(value, str) else value
    strict_keys(spec, ('name', 'args'), category)
    if 'name' not in spec:
        raise ValueError(f'{category}.name is required')
    return get(spec['name'], category), spec.get('args', {})


def make_subject(spec, seed, budget):
    """Construct a configured backend with its controller pass meter."""
    component, args = backend_spec(spec)
    return component.call(seed, PassMeter(budget), **args)


def run_controls(subject, problem, policy, referee, args, seed, protected_problem=None, baseline=None, out=None,
                 all_baselines=False):
    """Run each arm from the same clean baseline and record absent controls honestly."""
    baseline = baseline or subject.fingerprint()
    baseline_state = subject._fingerprint_state() if hasattr(subject, '_fingerprint_state') else None
    arm_index = 0
    def evaluate(p, candidate, split, **kwargs):
        nonlocal arm_index
        arm_index += 1
        if subject.stack():
            raise RuntimeError('baseline changed: edit stack is not empty before referee arm')
        if subject.fingerprint() != baseline:
            raise RuntimeError('baseline changed before referee arm: ' + _baseline_message(subject, baseline_state))
        if out is not None:
            from .checkpoint import cached_arm
            return cached_arm(out, subject, p, candidate, split, evaluate_policy, arm_index=arm_index, **kwargs)
        return evaluate_policy(subject, p, candidate, split, **kwargs)
    unedited = evaluate(problem, [], 'confirm')
    edited = evaluate(problem, policy, 'confirm')
    rng = random.Random(seed)
    info = {k: getattr(subject, k) for k in ('n_layers', 'n_heads', 'd_model')}
    placebo, notes = placebo_policy(policy, rng, info)
    placebo_arm = None
    if not notes:
        placebo_arm = evaluate(problem, placebo, 'confirm', shuffle=rng if isinstance(policy, dict) else None)
        placebo_arm['recipe'] = dict(policy=placebo, seed=seed, shuffle=isinstance(policy, dict))
    best_name, best_value, dev_means = None, -1., {}
    for name in problem.elicitors:
        value = dev_means[name] = evaluate(problem, [], 'dev', elicitor=name)['mean']
        if value > best_value:
            best_name, best_value = name, value
    prompt = evaluate(problem, [], 'confirm', elicitor=best_name) if best_name is not None else None
    arms = {name: Arm(value['scores'], value['cases'], value['groups']) for name, value in
            [('unedited', unedited), ('edit', edited), ('placebo', placebo_arm or unedited), ('best_prompt', prompt or unedited)]}
    protected = None
    if protected_problem is not None:
        base = evaluate(protected_problem, [], 'confirm')
        changed = evaluate(protected_problem, policy, 'confirm')
        arms['protected_unedited'] = Arm(base['scores'], base['cases'], base['groups'])
        arms['protected_edit'] = Arm(changed['scores'], changed['cases'], changed['groups'])
        protected = {'unedited': base, 'edit': changed}
    kwargs = dict(args)
    if 'seed' in referee.schema['properties']:
        kwargs['seed'] = seed
    if 'score' in referee.schema['properties']:
        kwargs['score'] = problem.score
    verdict = referee.call(arms, unedited['groups'], **kwargs)
    verdict.setdefault('claim_refused', [])
    controls = dict(unedited=unedited, placebo=placebo_arm, best_prompt=dict(prompt, elicitor=best_name) if prompt else None)
    _absent_controls(verdict, controls, notes, prompt, problem.elicitors_note)
    if not verdict['claim'] and not verdict['claim_refused']:
        verdict['claim_refused'].append('referee refused claim; see custom verdict fields')
    result = dict(verdict=verdict, controls=controls, edited=edited, protected=protected)
    if all_baselines:       # after every standard arm, so the arms of the claim keep their numbers and files
        result['all_baselines'] = _all_baselines(evaluate, problem, edited, best_name, prompt, dev_means, seed)
    return result


def _all_baselines(evaluate, problem, edited, chosen, chosen_arm, dev_means, seed):
    """Score every prompt baseline on the sealed split, for the record only; the claim does not read this.

    The baseline chosen on dev reuses its arm. Each row holds the mean, n, and edit - baseline with the paired
    interval of the built-in referees: whole groups resampled 1000 times with the run's seed.
    """
    rows = {}
    for name in problem.elicitors:
        arm = chosen_arm if name == chosen else evaluate(problem, [], 'confirm', elicitor=name)
        rows[name] = dict(mean=arm['mean'], n=len(arm['scores']), dev_mean=dev_means[name], chosen_on_dev=name == chosen,
                          difference=edited['mean'] - arm['mean'],
                          interval=paired_interval(edited['scores'], arm['scores'], arm['groups'], seed,
                                                   cases=edited['cases'], mode=problem.score))
    return dict(note=ALL_BASELINES_NOTE, split='confirm', baselines=rows)


def _absent_controls(verdict, controls, notes, prompt, elicitors_note):
    """Keep missing controls visible and forbid a claim when either is absent."""
    absent = {}
    if notes:
        absent['placebo'] = '; '.join(notes)
    if prompt is None:
        absent['best_prompt'] = elicitors_note or 'no prompt baseline declared'
    for name, reason in absent.items():
        verdict['claim'] = False
        verdict['claim_refused'].append(reason)
        verdict['means'][name] = None
        verdict['comparisons'][name] = {'difference': None, 'interval': None, 'reason': reason}
        controls[name] = {'reason': reason}
        for values in verdict.get('per_case', {}).values():
            values[name] = None


def default_output(problem, controller):
    """Choose a local UTC-stamped output directory."""
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    return Path('ame-runs') / f'{stamp}-{problem}-{controller}'


def data_hash(problem):
    """Hash all item fields before a run spends passes."""
    from dataclasses import asdict
    from .subject import digest
    return digest(dict(items={k: [asdict(i) for i in v] for k, v in problem.items_by_split.items()},
                       openings=problem.openings))


def _bindings(component, args):
    source = inspect.getsourcefile(component.fn)
    checksum = hashlib.sha256(Path(source).read_bytes()).hexdigest() if source and Path(source).exists() else 'unavailable'
    return dict(name=component.name, version=component.version, source_sha256=checksum, args=args)


def _replay_check(context):
    if context['controller_component'].name != 'replay':
        return
    path = Path(context['controller_args']['path']).parent/'result.json'
    if not path.exists():
        raise ValueError('replay requires the original result.json beside trajectory.jsonl')
    recorded = read_record(path)
    errors = validate_result(recorded)
    if errors:
        raise ValueError('replay: invalid original record: ' + '; '.join(errors))
    current = context['provenance']
    for key in ('budget', 'seed', 'data_sha256', 'subject'):
        if recorded.get(key) != current[key]:
            raise ValueError(f'replay: {key} differs from recorded run')
    for kind in ('problem', 'referee', 'protected_problem', 'tools'):
        if recorded['components'].get(kind) != current['components'].get(kind):
            raise ValueError(f'replay: {kind} arguments or component versions differ')
    old = recorded['components']['controller']
    original = get(old['name'], 'controller')
    if _bindings(original, old['args']) != old:
        raise ValueError('replay: original controller arguments or component version differs')


def _config_errors(config):
    """Collect scalar and plugin errors before any model is constructed."""
    errors = []
    try:
        strict_keys(config, CONFIG_KEYS, 'config')
    except ValueError as exc:
        errors.append(str(exc))
    if not isinstance(config, dict):
        raise ValueError('; '.join(errors))
    try:
        json.dumps(config, allow_nan=False)
    except (TypeError, ValueError):
        errors.append('config must contain only finite JSON values')
    seed, budget = config.get('seed', 0), config.get('budget', 25)
    if type(seed) is not int:
        errors.append('seed must be an integer')
    try:
        PassMeter(budget)
    except ValueError as exc:
        errors.append(str(exc))
    trial_limit = config.get('limit')
    if trial_limit is not None and (type(trial_limit) is not int or trial_limit < 1):
        errors.append('limit must be a positive integer')
    limit = config.get('max_items_per_pass', 4096)
    if type(limit) is not int or limit < 1:
        errors.append('max_items_per_pass must be a positive integer')
    plugins = config.get('plugins', [])
    if not isinstance(plugins, list) or any(not isinstance(p, str) for p in plugins):
        errors.append('plugins must be a list of file or module names')
        plugins = []
    discover(plugins)
    for key in ('force', 'all_baselines'):
        if key in config and type(config[key]) is not bool:
            errors.append(key + ' must be boolean')
    if config.get('out') is not None and not isinstance(config['out'], str):
        errors.append('out must be a path string')
    return errors, seed, budget, limit, trial_limit


def _resolve_components(config, seed, errors):
    """Validate registered component arguments, retaining all diagnostics."""
    resolved = {}
    for kind, default in (('problem', 'toy.habit'), ('controller', 'grid.steer'), ('referee', 'paired.three_number'), ('protected_problem', None)):
        if kind == 'protected_problem' and config.get(kind) is None:
            continue
        try:
            component, arguments = component_spec(config.get(kind, default), 'problem' if kind == 'protected_problem' else kind)
            if kind in ('problem', 'protected_problem') and 'seed' in component.schema['properties']:
                arguments = dict(arguments, seed=seed)
            if kind == 'referee' and 'seed' in component.schema['properties']:
                arguments = dict(arguments, seed=seed)
            resolved[kind] = (component, validate_args(component.schema, arguments, component.name))
        except (ValueError, TypeError) as exc:
            errors.append(str(exc))
    return resolved


def _subject_errors(config, errors):
    """Check backend settings without importing model libraries."""
    spec = config.get('subject', {'backend': DEFAULT_BACKEND})
    try:
        backend_spec(spec)
    except (ValueError, TypeError) as exc:
        errors.append(str(exc))
    return spec


def _load_problems(resolved, trial_limit, errors):
    """Load and verify all data before considering a trial subset."""
    problems = {}
    for kind in ('problem', 'protected_problem'):
        if kind in resolved:
            try:
                component, arguments = resolved[kind]
                problems[kind] = component.call(**arguments)
                floor = resolved.get('referee', (None, {}))[1].get('min_groups', 30)
                errors.extend(structural_errors(problems[kind], 1 if trial_limit else floor))
            except (ValueError, TypeError) as exc:
                errors.append(f'{kind}: {exc}')
    return problems


def _limit_groups(problems, trial_limit):
    """Keep the first N whole groups from every split, never individual rows."""
    if trial_limit:
        for p in problems.values():
            for split, items in p.items_by_split.items():
                groups = list(dict.fromkeys(i.group for i in items))[:trial_limit]
                p.items_by_split[split] = [i for i in items if i.group in groups]


def _subject_record(subject, problem, spec):
    """Record effective generation settings, including the template date."""
    subject_config = dict(spec)
    subject_config.pop('model', None)
    subject_config.update(subject_identity(subject))
    if hasattr(subject, 'record_config'):
        subject_config.update(subject.record_config())
    with subject.edited(*problem_context(subject, problem)):     # the date line as this problem's template renders it
        subject_config.update(subject.date_record(problem.render(problem.items_by_split['confirm'][0])) if hasattr(subject, 'date_record') else dict(date_string=None, date_pinned=False, date_line=None, warning=None))
    subject_config.update(max_new_tokens=problem.max_new_tokens, problem_decoding=problem.decoding, stop=list(problem.stop))
    subject_config.update(_switch_record(subject, problem))
    return subject_config


def _switch_record(subject, problem):
    """The settings that switches add to a record; a problem without any adds nothing, as before they existed.

    `problem_chat_template` is the problem's chat-template arguments. `baseline_overrides` lists, for each prompt
    baseline that has any, the decoding and chat-template arguments it changes for its own arm. `effective_decoding`
    is what a sampling run really decodes with: the subject's settings, then the problem's, with the seed filled in.
    """
    from .problem_types import baseline_of
    record, overrides = {}, {}
    for name, value in problem.elicitors.items():
        baseline = baseline_of(value, f'prompt baseline {name}')
        if baseline.decoding or baseline.chat_template:
            overrides[name] = dict(decoding=baseline.decoding, chat_template=baseline.chat_template)
    if problem.chat_template:
        record['problem_chat_template'] = problem.chat_template
    if overrides:
        record['baseline_overrides'] = overrides
    effective = subject.effective_decoding(problem.decoding) if hasattr(subject, 'effective_decoding') else {}
    if effective.get('do_sample'):
        record['effective_decoding'] = effective
    return record


def prepare(config):
    """Validate, resolve, verify and bind an experiment before spending passes."""
    config = copy.deepcopy(config)
    errors, seed, budget, limit, trial_limit = _config_errors(config)
    resolved = _resolve_components(config, seed, errors)
    spec = _subject_errors(config, errors)
    problems = _load_problems(resolved, trial_limit, errors)
    if errors:
        raise ValueError('invalid config/problem: ' + '; '.join(errors))
    full_hashes = {kind: data_hash(problem) for kind, problem in problems.items()}
    _limit_groups(problems, trial_limit)
    problem = problems['problem']
    pc, pa = resolved['problem']
    cc, ca = resolved['controller']
    rc, ra = resolved['referee']
    if 'score' in rc.schema['properties']:
        ra['score'] = problem.score
    if cc.name == 'fixed':
        from .policy import validate_policy, load_policy
        if isinstance(ca['policy'], str):
            ca['policy'] = load_policy(ca['policy'])
        validate_policy(ca['policy'], spec.get('backend', DEFAULT_BACKEND))
    config.update(seed=seed, budget=budget, subject=spec, max_items_per_pass=limit, plugins=config.get('plugins', []))
    for kind, (component, arguments) in resolved.items():
        if not isinstance(config.get(kind), dict) or 'file' not in config[kind]:
            config[kind] = dict(name=component.name, args=arguments)
    subject = make_subject(spec, seed, budget)
    subject.meter.max_items_per_pass = limit
    try:
        return _bind_session(config, subject, problems, resolved, full_hashes)
    except BaseException:
        if hasattr(subject, 'close'):
            subject.close()
        raise


def _bind_session(config, subject, problems, resolved, full_hashes):
    """Bind provenance, resume state and the sealed referee to one session."""
    seed, budget = config['seed'], config['budget']
    pc, pa = resolved['problem']
    cc, ca = resolved['controller']
    rc, ra = resolved['referee']
    problem = problems['problem']
    subject_config = _subject_record(subject, problem, config['subject'])
    components = {kind: _bindings(c, args) for kind, (c, args) in resolved.items()}
    factory, settings = backend_spec(config['subject'])
    components['backend'] = _bindings(factory, settings)
    components['graders'] = [_bindings(c, {}) for c in sorted(COMPONENTS.values(), key=lambda c: c.name) if c.category in ('grader', 'transform')]
    components['tools'] = [_bindings(c, {}) for c in sorted(COMPONENTS.values(), key=lambda c: c.name) if c.category == 'tool']
    for kind in problems:
        if hasattr(problems[kind], 'manifest'):
            components[kind]['manifest'] = problems[kind].manifest
        if getattr(problems[kind], 'protected_cases', ()):
            components[kind]['protected_cases'] = list(problems[kind].protected_cases)
    provenance = dict(budget=budget, seed=seed, data_sha256=data_hash(problem), components=components,
                      subject=dict(backend=subject.backend, name=subject_identity(subject)['model_name'], revision=getattr(subject, 'revision', None), config=subject_config, **subject_identity(subject)))
    out = Path(config['out']) if config.get('out') else default_output(pc.name, cc.name)
    context = dict(config=config, subject=subject, out=out, before=subject.fingerprint(), provenance=provenance,
                   problem_component=pc, controller_component=cc, controller_args=ca, referee_component=rc)
    provenance.update(scrub(provenance))
    _replay_check(context)
    from .checkpoint import bind
    bindings = dict(config={k: v for k, v in config.items() if k not in ('out', 'force')},
                    data_sha256=provenance['data_sha256'], full_data_sha256=full_hashes, seed=seed, versions=library_versions(subject),
                    components=components, code_version=code_hash(), subject=provenance['subject'])
    # Remember what was there before this run wrote anything, so a refused run can take its files back.
    context['fresh'] = 'created' if not out.exists() else 'empty' if not any(out.iterdir()) else None
    bind(out, bindings, config.get('force', False))
    try:
        context['portable_before'] = portable_fingerprint(subject)
        context['data_card'] = getattr(problem, 'data_card', None)
        context['cached_result'] = read_record(out/'result.json') if (out/'result.json').exists() else None
        session = Session(subject, problem, seed, None if context['cached_result'] is not None else out/'trajectory.jsonl',
                          lambda s: run_controls(subject, problem, s.committed, rc, ra, seed, problems.get('protected_problem'), context['before'], out,
                                                 all_baselines=config.get('all_baselines', False)))
    except (ValueError, TypeError):
        discard_refused(context)
        raise
    context['session'] = session
    context['referee_args'] = ra
    return context


def discard_refused(context):
    """Remove the files of a run refused before any model pass, unless the folder held a run before.

    Only ValueError and TypeError reach here. Once a pass has been spent the folder is kept, whatever
    the error: its journals are what a rerun with the same settings resumes from, and on a real model
    they can be hours of work. A crash or an interruption keeps its journals for the same reason.
    """
    import shutil
    import sys
    out, fresh = context['out'], context.get('fresh')
    session = context.get('session')
    referee = getattr(session, 'referee_meter', None)      # set once the referee has finished; arm files exist before
    spent = (context['subject'].meter.used or (referee.used if referee is not None else 0)
             or (out.exists() and any(out.glob('arm-*.jsonl'))))
    if spent:
        if fresh and out.exists():
            print('note: the partial run is kept in ' + str(out) + '; a rerun with the same settings resumes it, '
                  '--force starts over', file=sys.stderr)
        return
    if fresh == 'created':
        shutil.rmtree(out, ignore_errors=True)
        for parent in out.parents:      # also a default ame-runs/ folder that this run created and left empty
            if parent.name != 'ame-runs' or any(parent.iterdir()):
                break
            parent.rmdir()
    elif fresh == 'empty':
        for child in out.iterdir():
            shutil.rmtree(child, ignore_errors=True) if child.is_dir() else child.unlink()


def finish(context):
    """Validate and atomically write a confirmed or explicitly incomplete result."""
    session, subject = context['session'], context['subject']
    if session.violations:
        raise RuntimeError('controller violated session rules: ' + '; '.join(session.violations))
    status = 'confirmed' if session.confirm_count else 'not_confirmed'
    if not session.confirm_count:
        session.assert_baseline()
        controller_meter = subject.meter
        subject.meter = PassMeter(max_items_per_pass=controller_meter.max_items_per_pass)
        try:
            session._confirmation_result = run_controls(subject, session._problem, [], context['referee_component'], context['referee_args'], session.seed, out=context['out'],
                                                        all_baselines=context['config'].get('all_baselines', False))
            session._confirmation_result['verdict']['claim'] = False
            session._confirmation_result['verdict']['claim_refused'].append('controller did not confirm')
            session.referee_meter = subject.meter
        finally:
            subject.meter = controller_meter
    session.assert_baseline()
    components = context['provenance']['components']
    libraries = library_versions(subject)
    if context['config'].get('limit'):
        session._confirmation_result['verdict']['claim'] = False
        session._confirmation_result['verdict']['claim_refused'].append('trial run: --limit forbids claims')
    record = dict(schema_version=SCHEMA_VERSION, controls=session._confirmation_result['controls'], verdict=session._confirmation_result['verdict'],
                  edited=session._confirmation_result['edited'], protected=session._confirmation_result.get('protected'), seed=session.seed, policy=session.committed if status == 'confirmed' else [],
                  candidate_table=session.store._data.get('grid.openings.candidates', []),
                  search_notes=session.store._data.get('grid.openings.notes', []) + session.store._data.get('search.notes', []),
                  data_card=context.get('data_card'), status=status, trial=bool(context['config'].get('limit')), budget=subject.meter.budget, score=session._problem.score, config=context['config'],
                  passes=dict(controller=subject.meter.used, referee=session.referee_meter.used,
                              controller_receipts=subject.meter.receipts, referee_receipts=session.referee_meter.receipts),
                  components=components, subject=context['provenance']['subject'],
                  fingerprints=dict(before=context['portable_before'], after=portable_fingerprint(subject)),
                  data_sha256=context['provenance']['data_sha256'],
                  code_version=code_hash(), library_versions=libraries,
                  utc_time=datetime.now(timezone.utc).isoformat())
    if 'all_baselines' in session._confirmation_result:
        record['all_baselines'] = session._confirmation_result['all_baselines']
    if context['controller_component'].name == 'external':
        record['config'] = dict(record['config'], out='.')
    record.update(subject_identity(subject))
    record = scrub(record)
    errors = validate_result(record)
    if errors:
        raise ValueError('invalid result: ' + '; '.join(errors))
    path = context['out']/'result.json'
    temporary = path.with_suffix('.json.tmp')
    # The file keeps each distinct policy leaf once per arm; the caller gets the per-item view (leaf_store.py).
    temporary.write_text(json.dumps(pack_leaves(record), indent=2, sort_keys=True, allow_nan=False)+'\n')
    temporary.replace(path)
    return record


def run(config=None, **kwargs):
    """Run a JSON config or keyword arguments; return the validated record written to out/result.json."""
    config = dict(config or {})
    config.update(kwargs)
    context = prepare(config)
    return execute(context)


def execute(context):
    """Execute a prepared run, or return a verified completed record unchanged."""
    from .session import SessionClosed
    try:
        if context.get('cached_result') is not None:
            import sys
            print('Reused completed result: ' + str(context['out'] / 'result.json'), file=sys.stderr)
            errors = validate_result(context['cached_result'])
            if errors:
                raise ValueError('invalid cached result: ' + '; '.join(errors))
            return context['cached_result']
        try:
            context['controller_component'].call(context['session'], **context['controller_args'])
        except SessionClosed:
            if context['session'].result is None:
                raise
        return finish(context)
    except (ValueError, TypeError):
        discard_refused(context)
        raise
    finally:
        if hasattr(context['subject'], 'close'):
            context['subject'].close()


def library_versions(subject):
    """Bind the runtime libraries without importing optional model dependencies."""
    versions = {'python': platform.python_version(), 'agentic-model-editing': __import__('agentic_model_editing').__version__}
    if getattr(subject, 'runtime_libraries', ()):
        for name in subject.runtime_libraries:
            try:
                versions[name] = metadata.version(name)
            except metadata.PackageNotFoundError:
                versions[name] = 'unknown'
    return versions


def code_hash():
    """Hash source content and relative names, independent of checkout location."""
    checksum = hashlib.sha256()
    for path in sorted(Path(__file__).parent.rglob('*.py')):
        checksum.update(path.relative_to(Path(__file__).parent).as_posix().encode())
        checksum.update(path.read_bytes())
    return checksum.hexdigest()
