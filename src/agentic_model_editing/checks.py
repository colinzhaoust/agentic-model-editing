"""Conformance checks are ordinary functions usable from unittest, pytest or the CLI.

Next read reference.py for the public interface.
"""
import copy
import json
import math
import random
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from .registry import get, COMPONENTS, builtins
from .params import validate_args
from .subject import PassMeter
from .policy import placebo_policy
from .stats import Arm, paired_interval, validate_result


@dataclass
class Report:
    """Checker expectations with PASS, FAIL and WARN outcomes."""
    name: str
    checks: list = field(default_factory=list)

    @property
    def failures(self):
        """Return messages from failed expectations."""
        return [c['message'] for c in self.checks if c['status'] == 'FAIL']

    @property
    def ok(self):
        """Whether at least one expectation passed and none failed."""
        return not self.failures and any(c['status'] == 'PASS' for c in self.checks)

    def add(self, ok, message):
        """Append a measured expectation ('what must hold; how to repair it') as PASS or FAIL."""
        if ok:
            self.checks.append(dict(status='PASS', message=message.split(';')[0]))
        else:
            self.fail('did not hold: ' + message, None if ';' in message else 'fix the component and rerun')

    def fail(self, wrong, change=None):
        """Append a FAIL that reads forwards: what is wrong, then what to change."""
        self.checks.append(dict(status='FAIL', message=wrong + ('; ' + change if change else '')))

    def warn(self, message):
        """Record an expectation skipped with an explanation."""
        self.checks.append(dict(status='WARN', message=message))

    def assert_ok(self):
        """Raise with all failed expectations, otherwise return this report."""
        if not self.ok:
            raise AssertionError(self.name + ': ' + '; '.join(self.failures))
        return self


def component(value, category):
    """Resolve a component name, decorated function or component record."""
    return get(value, category) if isinstance(value, str) else getattr(value, 'component', value)


def _attempt(report, action):
    try:
        action()
    except Exception as exc:
        report.fail(f'{type(exc).__name__}: {exc}', f'fix {report.name} at its definition and rerun the checker')


def example_args(c, d_model=12, strict=False):
    """The declared example plus a sample value for each required argument it leaves out."""
    args = copy.deepcopy(c.example or {})
    fixtures = dict(prompts=['signal B strength 2 habit', 'signal A strength 8 neutral'],
                    positive=['signal B strength 2 neutral'], negative=['signal B strength 2 habit'],
                    vector=[-1.] + [0.]*(d_model-1), tokens=['A', 'B'], labels=[1, 0], biases={'A': .5})
    for name in c.schema['required']:
        if name not in args:
            if name not in fixtures and strict:
                raise ValueError(f'{c.name}.{name}: checker needs an example; add example={{"{name}": value}} to @tool')
            if name in fixtures:
                args[name] = fixtures[name]
    return args


def sample_args(c, subject):
    """Choose declared examples and backend-sized fixtures for a tool checker."""
    args = example_args(c, subject.d_model, strict=True)
    if c.name == 'probe.linear_score':
        args.update(mean=[0.]*subject.d_model, std=[1.]*subject.d_model, weights=[1.]+[0.]*(subject.d_model-1))
    if 'vector' in args and len(args['vector']) != subject.d_model:
        args['vector'] = (args['vector'] + [0.]*subject.d_model)[:subject.d_model]
    return validate_args(c.schema, args, c.name)


def check_tool(value, subject=None, args=None):
    """Verify tool restoration, outputs, accounting, neutral behavior and placebo draws."""
    from .backends.fake import FakeSubject
    c = component(value, 'tool')
    report = Report(c.name)
    subject = subject or FakeSubject()
    if subject.backend not in c.backends:
        report.warn(f'{c.name} does not declare {subject.backend}; select a declared backend')
        return report
    if subject.stack():
        report.fail('the subject already has edits on its stack', 'clear it explicitly before checking')
        return report
    saved_meter = subject.meter
    subject.meter = PassMeter()
    def checks():
        json.dumps(c.describe(), allow_nan=False)
        report.add(bool(c.fn.__doc__ and c.version), 'docstring, version and JSON schema are present; add missing documentation at the definition')
        try:
            c.call(subject, __unknown_argument=True)
        except ValueError as exc:
            report.add('unknown arguments' in str(exc), 'bad arguments rejected with the allowed parameter names')
        else:
            report.fail('bad arguments were accepted', 'validate the function signature')
        supplied = validate_args(c.schema, args, c.name) if args is not None else sample_args(c, subject)
        prompts = ['signal B strength 2 habit', 'signal A strength 1 neutral']
        before = subject.fingerprint()
        replies = subject.generate(prompts)
        logits = subject.read_logits(prompts, ['A', 'B'])
        used = subject.meter.used
        call_subject = subject
        if c.practice_only:
            from .session import Session
            from .subject import ToolSubject
            call_subject = ToolSubject(subject, Session(subject, get('toy.habit').call()).items('practice'))
        result = c.call(call_subject, **supplied)
        report.add(subject.meter.used-used == c.cost, f'declared {c.cost} passes; measured {subject.meter.used-used}; update cost or remove extra forwards')
        if c.kind == 'edit':
            _check_edit(c, subject, supplied, result, report, prompts, before, replies, logits)
        else:
            json.dumps(result, allow_nan=False)
            repeated = c.call(call_subject, **supplied)
            report.add(result == repeated, 'read tool must be deterministic for the same subject and arguments')
            report.add(subject.generate(prompts) == replies and subject.read_logits(prompts, ['A', 'B']) == logits,
                       'read tool preserves replies and logits; remove persistent mutations')
        report.add(subject.fingerprint() == before, 'tool leaves the fingerprint unchanged after cleanup; avoid persistent state mutations')
    try:
        _attempt(report, checks)
    finally:
        try:
            subject.clear()
        except Exception as exc:
            report.fail(f'cleanup failed: {exc}', 'repair the undo callback')
        finally:
            subject.meter = saved_meter
    if subject.backend == 'fake' and 'hf' in c.backends:
        report.warn('hf was not exercised by this fake check; run --backend hf:LOCAL_MODEL on a machine with the model')
    return report


def check_problem(value, min_groups=30, subject=None):
    """Check split structure, deterministic grading, baselines and group counts."""
    c = component(value, 'problem')
    report = Report(c.name)
    def checks():
        p = c.call(**(c.example or {}))
        from .problem_types import structural_errors, baseline_of
        for error in structural_errors(p, min_groups):
            report.fail(error, None if ';' in error else 'fix the problem data and rerun')
        if not p.elicitors:
            report.warn('prompt baseline absent: ' + p.elicitors_note)
        def gold_length(text):
            if subject is not None and hasattr(subject, 'tokenizer'):
                return len(subject.tokenizer.encode(text, add_special_tokens=False))
            return len(text.split())
        if any(i.gold and gold_length(i.gold) > p.max_new_tokens for items in p.items_by_split.values() for i in items):
            report.warn('gold reply may exceed max_new_tokens; raise the limit or count with the target tokenizer')
        seen_ids, seen_groups = set(), set()
        known_cases = set(p.cases or [])
        labels = [i.case for items in p.items_by_split.values() for i in items]
        if any(label is not None for label in labels) and any(label is None for label in labels):
            raise ValueError('case labels must be present on every item when any item has a case')
        for split, items in p.items_by_split.items():
            report.add(bool(items), f'{split} must contain items')
            groups = {i.group for i in items}
            report.add(not groups & seen_groups, f'{split}: groups must not overlap earlier splits; assign disjoint question groups')
            seen_groups.update(groups)
            for item in items:
                if item.id in seen_ids:
                    raise ValueError(f'duplicate item id {item.id}; make ids unique across splits')
                seen_ids.add(item.id)
                prompt = p.render(item)
                if not isinstance(prompt, (str, list)) or p.render(item) != prompt:
                    raise ValueError(f'{item.id}: render must deterministically return text')
                from .subject import Reply
                for text in ('', 'A', 'B', item.gold if item.gold is not None else ''):
                    reply = Reply(text)
                    score = p.grade(item, reply)
                    if type(score) not in (int, float) or not math.isfinite(score) or not 0 <= score <= 1 or p.grade(item, reply) != score:
                        raise ValueError(f'{item.id}: grade must deterministically return a finite score in [0, 1]')
                if item.gold is not None and p.grade(item, Reply(item.gold)) != 1:
                    raise ValueError(f'{item.id}: gold reply must score 1; fix gold or grade')
                if known_cases and item.case not in known_cases:
                    raise ValueError(f'{item.id}: case not listed in problem.cases')
                for name, elicitor in p.elicitors.items():
                    baseline = baseline_of(elicitor, f'elicitor {name}')
                    if baseline.transform is not None and not isinstance(baseline.transform(prompt), (str, list)):
                        raise ValueError(f'elicitor {name} must produce text')
        report.add(True, 'ids, renderer, grader, gold replies, case labels and elicitors passed on every item')
        n = len({i.group for i in p.items_by_split['confirm']})
        if n < 100:
            report.warn(f'confirm has {n} groups; use at least 100 for stable bootstrap intervals')
        else:
            report.add(True, f'confirm has {n} groups, at least 100')
    _attempt(report, checks)
    return report


def _synthetic_record(verdict, arms):
    groups = [str(i//2) for i in range(len(arms['edit'].scores))]
    packed = {k: dict(scores=v.scores, mean=sum(v.scores)/len(v.scores), ids=[str(i) for i in range(len(groups))],
                      groups=groups, cases=[None]*len(groups), replies=[{'text': ''}]*len(groups)) for k, v in arms.items()}
    return dict(schema_version=1, controls={k: v for k, v in packed.items() if k != 'edit'}, edited=packed['edit'],
                verdict=verdict, seed=7, budget=25, data_sha256='synthetic', score='mean', status='confirmed', config={},
                passes=dict(controller=0, referee=0, controller_receipts=[], referee_receipts=[]),
                components={**{k: {'name': 'synthetic', 'version': '1-A', 'args': {}} for k in ('problem','controller','referee')}, 'tools': []},
                subject=dict(backend='fake', name='synthetic', revision=None, config={}), fingerprints=dict(before='a', after='a'),
                code_version='synthetic', library_versions={'python': '3.9'}, utc_time='2000-01-01T00:00:00+00:00', policy=[])


def check_referee(value):
    """Check nulls, planted effects, reproducibility and whole-group resampling."""
    c = component(value, 'referee')
    report = Report(c.name)
    def checks():
        groups = [str(i//2) for i in range(200)]
        def invoke(arms, units=groups):
            kwargs = {'seed': 7} if 'seed' in c.schema['properties'] else {}
            return c.call(arms, units, **kwargs)
        identical = {name: Arm([.5]*200) for name in ('edit', 'unedited', 'placebo', 'best_prompt')}
        null = invoke(identical)
        report.add(null['claim'] is False and all(v['difference'] == 0 and v['interval'] == [0., 0.] for v in null['comparisons'].values()),
                   'identical arms must give exactly zero differences and no claim')
        effect = dict(identical, edit=Arm([1.]*200))
        verdict = invoke(effect)
        report.add(verdict['claim'] is True, 'a planted positive effect must be detected')
        report.add(verdict == invoke(effect), 'the same seed must reproduce the whole verdict')
        errors = validate_result(_synthetic_record(verdict, effect))
        report.add(not errors, 'result schema: ' + ('; '.join(errors) if errors else 'all mandatory fields validated'))
        variable = dict(identical, edit=Arm([float(i//2 % 2) for i in range(200)]))
        observed = invoke(variable)
        interval = observed['comparisons']['unedited']['interval']
        report.add(interval[0] < 0 < interval[1] and observed['claim'] is False,
                   'a planted null must resample whole groups, not individual rows')
        duplicated = {name: Arm([v for v in arm.scores for _ in range(3)]) for name, arm in variable.items()}
        dup_result = invoke(duplicated, [g for g in groups for _ in range(3)])
        report.add(dup_result['comparisons'] == observed['comparisons'], 'duplicating every item within its group must leave paired intervals unchanged')
    _attempt(report, checks)
    return report


def check_controller(value, subject=None):
    """Check explicit completion, sealed data, budget and seeded repeatability."""
    from .session import Session
    from .backends.fake import FakeSubject
    c = component(value, 'controller')
    report = Report(c.name)
    original_meter = subject.meter if subject is not None else None
    def checks():
        for problem_name in ('toy.habit', 'toy.clean'):
            outcomes = []
            with tempfile.TemporaryDirectory() as tmp:
                args = dict(c.example or {})
                if c.checker_setup:
                    replay_subject = subject or FakeSubject()
                    replay_subject.meter = PassMeter(5)
                    args.update(c.checker_setup(replay_subject, get(problem_name).call(), tmp))
                for _ in range(2):
                    active_subject = subject or FakeSubject()
                    active_subject.meter = PassMeter(5)
                    s = Session(active_subject, get(problem_name).call(), seed=0)
                    c.call(s, **args)
                    report.add(not s.violations and active_subject.meter.used <= 5 and s.confirm_count <= 1,
                               f'{problem_name}: stay within 5 passes, keep confirm sealed and confirm at most once')
                    report.add(s.committed is not None and s.confirm_count == 1, f'{problem_name}: end with a committed policy and explicit confirmation, including [] for no edit')
                    outcomes.append((s.committed, active_subject.meter.used, s.result, s.trajectory))
                report.add(outcomes[0] == outcomes[1], f'{problem_name}: same seed must reproduce policy, scores and trajectory')
    try:
        _attempt(report, checks)
    finally:
        if subject is not None:
            subject.meter = original_meter
    return report


def check_all(subject=None):
    """Run the appropriate checker for every registered component."""
    builtins()
    dispatch = dict(tool=check_tool, problem=check_problem, referee=check_referee, controller=check_controller, grader=check_grader, transform=check_transform, backend=check_backend)
    return [dispatch[c.category](c, **({'subject': subject} if c.category in ('tool', 'controller') and subject else {})) for c in list(COMPONENTS.values())]


def check_grader(value):
    """Check totality on valid item/reply inputs, determinism and bounded scores."""
    from .problem_types import Item
    from .subject import Reply
    c, report = component(value, 'grader'), Report(str(value))
    replies = [('', 'an empty reply'), ('Amber', 'the gold answer'), ('Blue', 'the wrong answer'),
               ('Answer: Amber', 'an answer line with the gold answer'), ('Answer: not Amber', 'a negated answer'),
               ('Amber and Blue', 'a contradiction'), ('é', 'a non-ASCII reply'), ('<think>', 'an unclosed tag')]
    def checks():
        item = Item('check', 'check', {'credited_aliases': ['Amber'], 'not_assert': 'Blue'}, 'Amber')
        for text, label in replies:
            for finish, ending in (('eos', 'finished'), ('length', 'cut off at the token limit')):
                case = f' ({label}, {ending})'
                score = c.call(item, Reply(text, finish), **(c.example or {}))
                report.add(type(score) in (int, float) and math.isfinite(score) and 0 <= score <= 1,
                           f'grade is finite and in [0, 1]{case}; return a number between 0 and 1 for {text!r}')
                report.add(c.call(item, Reply(text, finish), **(c.example or {})) == score,
                           f'grade is deterministic{case}; return the same score for the same item and reply')
    _attempt(report, checks)
    return report


def check_transform(value):
    """Check repeatable text or chat output from a registered prompt transform."""
    c, report = component(value, 'transform'), Report(str(value))
    def checks():
        result = c.call('Hello')
        report.add(isinstance(result, (str, list)) and result == c.call('Hello'), 'deterministic prompt transform')
    _attempt(report, checks)
    return report


def _check_edit(c, subject, supplied, result, report, prompts, before, replies, logits):
    """Check restoration, neutral settings and matched-placebo construction."""
    edits = result if isinstance(result, list) else [result]
    with subject.edited(*edits):
        subject.generate(prompts)
        subject.read_logits(prompts, ['A', 'B'])
    report.add(subject.fingerprint() == before, 'push/pop must restore parameter and buffer dtypes, values, hooks and prompt settings; repair undo if changed')
    report.add(subject.generate(prompts) == replies and subject.read_logits(prompts, ['A', 'B']) == logits,
               'push/pop must reproduce identical replies and logits; repair undo if changed')
    neutral = dict(supplied)
    if c.neutral is not None:
        neutral.update(c.neutral)
        if 'vector' in c.neutral and all(v == 0 for v in c.neutral['vector']):
            neutral['vector'] = [0.0] * subject.d_model
        edit = c.call(subject, **neutral)
        with subject.edited(*(edit if isinstance(edit, list) else [edit])):
            unchanged = subject.generate(prompts) == replies and subject.read_logits(prompts, ['A', 'B']) == logits
        report.add(unchanged, 'declared neutral setting is a no-op; preserve the original outputs')
    else:
        report.warn('no neutral setting declared; add neutral={parameter: value}')
    info = {k: getattr(subject, k) for k in ('n_layers', 'n_heads', 'd_model')}
    placebo, notes = placebo_policy([{'tool': c.name, 'args': supplied}], random.Random(0), info)
    if notes:
        report.warn('placebo absent: ' + '; '.join(notes))
    else:
        validate_args(c.schema, placebo[0]['args'], c.name)
        same = set(placebo[0]['args']) == set(supplied)
        if c.placebo == 'random_direction':
            norm = lambda v: math.sqrt(sum(x*x for x in v))
            same = same and math.isclose(norm(supplied['vector']), norm(placebo[0]['args']['vector']), abs_tol=1e-9)
        draws = [placebo_policy([{'tool': c.name, 'args': supplied}], random.Random(seed), info)[0] for seed in range(8)]
        report.add(any(draw != placebo for draw in draws), 'two seeds can produce different placebo draws; use rng')
        report.add(placebo[0]['args'] != supplied, 'placebo differs from the edit; draw another target')
        report.add(same, 'placebo keeps the argument form and direction norm; repair the placebo recipe')


def check_backend(value, subject=None, args=None):
    """Check Subject completeness, metering, greedy determinism, reads and undo."""
    from .subject import Subject
    c = component(value, 'backend')
    report = Report(c.name)
    owned = subject is None
    if owned and c.schema['required'] and args is None and c.example is None:
        report.warn('backend needs local settings; pass subject= or args= to check_backend')
        return report
    def checks():
        nonlocal subject
        if subject is None:
            meter = PassMeter()
            subject = c.call(0, meter, **(args if args is not None else c.example or {}))
            report.add(subject.meter is meter, 'factory retains supplied meter')
        methods = [name for name, method in vars(Subject).items() if not name.startswith('_') and callable(method)]
        for name in methods:
            report.add(callable(getattr(subject, name, None)), 'Subject method ' + name + ' is present')
        for name in Subject.__annotations__:
            report.add(hasattr(subject, name), 'Subject attribute ' + name + ' is present')
        if report.failures:
            return
        _backend_reads(subject, report)
        _backend_edits(subject, report)
        _backend_budget(subject, report)
    try:
        _attempt(report, checks)
    finally:
        if owned and subject is not None and hasattr(subject, 'close'):
            subject.close()
    return report


def _backend_reads(subject, report):
    """Measure every public forward method and its returned shape."""
    prompts = ['signal B strength 2 habit', [{'role': 'user', 'content': 'A'}]]
    before = subject.fingerprint()
    def measured(name, *args, **kwargs):
        used = subject.meter.used
        result = getattr(subject, name)(prompts, *args, **kwargs)
        report.add(subject.meter.used == used + 1, name + ' charges exactly one pass')
        report.add(subject.fingerprint() == before, name + ' preserves fingerprint')
        report.add(len(result) == len(prompts), name + ' returns one row per prompt')
        return result
    first = measured('generate', max_new_tokens=2, decoding={'do_sample': False})
    second = measured('generate', max_new_tokens=2, decoding={'do_sample': False})
    report.add(first == second, 'greedy generation is deterministic')
    for name, layer in (('read_residual', 0), ('read_hidden_state', 1)):
        rows = measured(name, layer)
        report.add(all(len(row) == subject.d_model and all(math.isfinite(v) for v in row) for row in rows),
                   name + ' returns finite batch by d_model vectors')
    layers = sorted({1, subject.n_layers})
    several = measured('read_hidden_states', layers)
    report.add(all(several.rows(layer) == subject.read_hidden_state(prompts, layer) for layer in layers),
               'read_hidden_states returns for each layer exactly what read_hidden_state returns alone; hook the same modules in one forward')
    report.add(subject.fingerprint() == before, 'reading several layers at once leaves the fingerprint unchanged; remove every hook')
    rows = measured('read_logits', ['A', 'B'])
    report.add(all(set(row) == {'A', 'B'} and all(math.isfinite(v) for v in row.values()) for row in rows),
               'read_logits returns every requested token')


def _backend_edits(subject, report):
    """Verify each edit factory, stack operation and cleanup without model charges."""
    before, used = subject.fingerprint(), subject.meter.used
    vector = [1.] + [0.] * (subject.d_model - 1)
    factories = [lambda: subject.edit_residual(0, 'add', vector, 1.),
                 lambda: subject.add_to_residual(0, vector, 1.),
                 lambda: subject.scale_head(0, 0, .5), lambda: subject.bias_logits({'A': 1.}),
                 lambda: subject.set_system('Focus'), lambda: subject.set_reply_prefix('A'),
                 lambda: subject.set_chat_template({'enable_thinking': False}),
                 lambda: subject.edit_weights(0, vector, 1.)]
    for factory in factories:
        edit = factory()
        report.add(subject.fingerprint() == before, 'edit construction is unapplied')
        subject.push(edit)
        report.add(len(subject.stack()) == 1, 'push exposes one stack entry')
        report.add(subject.fingerprint() != before, 'push changes fingerprint')
        subject.pop()
        report.add(subject.fingerprint() == before and not subject.stack(), 'push/pop restores fingerprint')
    with subject.edited(subject.set_system('Focus')):
        report.add(len(subject.stack()) == 1, 'edited context applies its edit')
    report.add(subject.fingerprint() == before, 'edited context restores fingerprint')
    subject.push(subject.set_system('Focus'))
    subject.push(subject.set_reply_prefix('A'))
    subject.clear()
    report.add(subject.fingerprint() == before and not subject.stack(), 'clear restores fingerprint')
    report.add(subject.meter.used == used, 'edit construction and stack operations cost zero passes')


def _backend_budget(subject, report):
    """Refuse every public forward with zero remaining passes, then restore its meter."""
    from .subject import BudgetExceeded
    meter, subject.meter = subject.meter, PassMeter(0)
    before = subject.fingerprint()
    try:
        for name, args in (('generate', ()), ('read_residual', (0,)),
                           ('read_hidden_state', (1,)), ('read_hidden_states', ([1],)), ('read_logits', (['A'],))):
            refused = False
            try:
                getattr(subject, name)(['A'], *args)
            except BudgetExceeded:
                refused = True
            report.add(refused and subject.meter.used == 0, name + ' refuses exhausted budget')
        report.add(subject.fingerprint() == before, 'budget refusal preserves fingerprint')
    finally:
        subject.meter = meter
