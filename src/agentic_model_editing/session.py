"""Controller surface, sealed confirmation, batch evaluation and append-only trajectories.

Next read reference.py for the public interface.
"""
import copy
import json
import math
from collections.abc import MutableMapping
from dataclasses import asdict
from pathlib import Path
from .registry import COMPONENTS, builtins, get
from .params import validate_args
from .problem_types import PublicProblem, PublicSplits, SealedSplitError
from .subject import Edit, Ref, ToolSubject, _baseline_message
from .policy import validate_policy, load_policy
from .stats import mean_score


def json_value(value):
    """Convert edits and scratch references to JSON-compatible values."""
    if isinstance(value, Ref):
        return value.to_json()
    if isinstance(value, Edit):
        return value.description
    if isinstance(value, list):
        return [json_value(v) for v in value]
    if isinstance(value, dict):
        return {k: json_value(v) for k, v in value.items()}
    return value


class Scratch(MutableMapping):
    """A copied JSON scratch store that closes when the session confirms."""
    def __init__(self, session):
        self._data, self._session = {}, session

    def __getitem__(self, key):
        self._session._active()
        return copy.deepcopy(self._data[key])

    def __setitem__(self, key, value):
        self._session._active()
        value = json_value(value)
        json.dumps(value, allow_nan=False)
        self._data[key] = copy.deepcopy(value)
        self._session._log('store', {'key': key, 'value': value})

    def __delitem__(self, key):
        self._session._active()
        del self._data[key]
        self._session._log('store_delete', {'key': key})

    def __iter__(self):
        self._session._active()
        return iter(self._data)

    def __len__(self):
        self._session._active()
        return len(self._data)


class Tools:
    """Validated tool calls by name, item lookup or dotted attribute."""
    def __init__(self, session):
        self.session = session

    def __call__(self, name, **args):
        return self.session._call(name, args)

    def __getitem__(self, name):
        return lambda **args: self(name, **args)

    def __getattr__(self, name):
        return _ToolNamespace(self, name)


class _ToolNamespace:
    def __init__(self, tools, name):
        self._tools, self._name = tools, name

    def __getattr__(self, name):
        return _ToolNamespace(self._tools, self._name + '.' + name)

    def __call__(self, **args):
        return self._tools(self._name, **args)


def resolve(value, store):
    """Replace scratch references recursively with copied stored values."""
    if isinstance(value, Ref):
        return resolve(store[value.name], store)
    if isinstance(value, dict):
        if set(value) == {'$ref'}:
            return resolve(store[value['$ref']], store)
        return {k: resolve(v, store) for k, v in value.items()}
    if isinstance(value, list):
        return [resolve(v, store) for v in value]
    return value


def _invoke(subject, call, prompts=None, practice=None, seed=0):
    c = get(call['tool'], 'tool')
    if subject.backend not in c.backends:
        raise ValueError(f'{c.name}: backend {subject.backend} unsupported')
    args = dict(call.get('args', {}))
    if prompts is not None:
        args['prompts'] = prompts
    subject.meter.require(c.cost)
    return c.call(ToolSubject(subject, practice, seed), **args)


def _edits(subject, policy):
    edits = []
    for call in policy:
        result = _invoke(subject, call)
        edits.extend(result if isinstance(result, list) else [result])
    return edits


def policy_cost(policy):
    """Conservative total of every reachable read and leaf generation."""
    if isinstance(policy, dict):
        r = policy['route']
        extra = policy_cost(r['missing']) if isinstance(r.get('missing'), (dict, list)) else 0
        return get(r['score']['tool']).cost + policy_cost(r['above']) + policy_cost(r['below']) + extra
    return 1 + sum(get(c['tool']).cost for c in policy)


def route_assignments(subject, policy, prompts, items, readings=None):
    """Read unedited prompts once per distinct call, then select complete leaves."""
    import operator
    compare = dict(gt=operator.gt, ge=operator.ge, lt=operator.lt, le=operator.le, eq=operator.eq)
    readings = {} if readings is None else readings
    visited = set()
    def choose(node, index):
        if not isinstance(node, dict):
            return node
        route = node['route']
        call = route['score']
        key = json.dumps(call, sort_keys=True)
        visited.add(key)
        if key not in readings:
            inputs = prompts
            if 'field' in get(call['tool']).schema['properties']:
                inputs = [dict(item.data, messages=item.messages or (p if isinstance(p, list) else None),
                               prompt=p) for item, p in zip(items, prompts)]
            readings[key] = _invoke(subject, call, inputs)
            if len(readings[key]) != len(items):
                raise ValueError('route score must return one value per item')
        score = readings[key][index]
        if score is None:
            missing = route.get('missing', 'error')
            if isinstance(missing, (list, dict)):
                return choose(missing, index)
            if missing == 'abstain':
                return None
            if missing == 'error':
                raise ValueError('route score is missing and route.missing is error')
            branch = missing
        else:
            if type(score) not in (int, float) or not math.isfinite(score):
                raise ValueError('route score must be finite or None')
            branch = 'above' if compare[route.get('comparator', 'gt')](score, route['threshold']) else 'below'
        return choose(route[branch], index)
    leaves = [choose(policy, i) for i in range(len(items))]
    return leaves, {key: value for key, value in readings.items() if key in visited}


def problem_context(subject, problem):
    """The edits that hold for every generation and read of a problem: its chat-template arguments, if any."""
    return [subject.set_chat_template(problem.chat_template)] if problem.chat_template else []


def _arm_settings(subject, problem, elicitor, prompts):
    """Resolve one arm: its prompts, the context edits around it and its decoding.

    A prompt baseline may transform the prompts, set a system text, merge its own decoding over the
    problem's and override chat-template arguments per key; all of it holds for this arm only.
    """
    from .problem_types import baseline_of
    template, decoding, edits = dict(problem.chat_template), problem.decoding, []
    if elicitor is not None:
        baseline = baseline_of(problem.elicitors[elicitor], f'prompt baseline {elicitor}')
        if baseline.transform is not None:
            prompts = [baseline.transform(p) for p in prompts]
        if baseline.system is not None:
            edits.append(subject.set_system(baseline.system))
        if baseline.decoding:
            decoding = dict(problem.decoding, **baseline.decoding)
        template.update(baseline.chat_template)
    if template:
        edits.insert(0, subject.set_chat_template(template))
    return prompts, edits, decoding


def _generate_leaves(subject, problem, leaves, prompts, on_item=None, decoding=None):
    """Generate each selected leaf cohort; publish each reply before the next cohort.

    A leaf's edits, a weight edit included, are on the stack only while its own cohort is generated.
    """
    from .subject import Reply
    decoding = problem.decoding if decoding is None else decoding
    cohorts, replies = {}, [None] * len(prompts)
    for i, leaf in enumerate(leaves):
        cohorts.setdefault(json.dumps(leaf, sort_keys=True), []).append(i)
    for key, selected in cohorts.items():
        leaf = json.loads(key)
        if leaf is None:
            batch = [Reply('', 'abstain', 0) for _ in selected]
        else:
            with subject.edited(*_edits(subject, leaf)):
                batch = subject.generate([prompts[i] for i in selected], max_new_tokens=problem.max_new_tokens,
                                         decoding=decoding, stop=problem.stop,
                                         on_reply=(lambda i, r: on_item(selected[i], r)) if on_item else None)
        if len(batch) != len(selected):
            raise ValueError('generate must return one reply per item')
        for i, reply in zip(selected, batch):
            replies[i] = reply
            if on_item and leaf is None:
                on_item(i, reply)
    return replies


def evaluate_policy(subject, problem, policy, split, shuffle=None, elicitor=None, on_item=None):
    """Return grades, replies, selected leaves and raw read-outs from a temporary edit."""
    items = problem.items_by_split[split]
    prompts, context, decoding = _arm_settings(subject, problem, elicitor, [problem.render(i) for i in items])
    subject.meter.require(policy_cost(policy))
    with subject.edited(*context):
        leaves, readings = route_assignments(subject, policy, prompts, items)
        if shuffle is not None:
            shuffle.shuffle(leaves)
        replies = _generate_leaves(subject, problem, leaves, prompts, on_item, decoding)
    scores = [problem.grade(item, reply) for item, reply in zip(items, replies)]
    if any(type(s) not in (int, float) or not math.isfinite(s) or not 0 <= s <= 1 for s in scores):
        raise ValueError('grade must return a finite score in [0, 1] for every reply')
    cases = [i.case for i in items]
    return dict(scores=scores, mean=mean_score(scores, cases, problem.score), cases=cases,
                ids=[i.id for i in items], groups=[i.group for i in items], replies=[asdict(r) for r in replies],
                leaves=leaves, readouts=readings)


class SessionClosed(RuntimeError):
    """An operation attempted to change a completed session."""


class Session:
    """The controller interface for reads, candidate evaluation, commitment and confirmation."""
    def __init__(self, subject, problem, seed=0, trajectory=None, confirm_handler=None):
        self._subject, self._problem = subject, problem
        self.seed = seed
        self._closed = False
        self.violations = []
        self.confirm_count = 0
        self._committed = None
        self._trajectory = []
        self._baseline = subject.fingerprint()
        self._baseline_state = subject._fingerprint_state() if hasattr(subject, '_fingerprint_state') else None
        self._trajectory_path = Path(trajectory) if trajectory else None
        if self._trajectory_path:
            self._trajectory_path.parent.mkdir(parents=True, exist_ok=True)
            self._trajectory_path.write_text('')
        self._confirm_handler = confirm_handler
        public_items = copy.deepcopy({k: v for k, v in problem.items_by_split.items() if k != 'confirm'})
        rendered = {item.id: problem.render(item) for items in public_items.values() for item in items}
        from dataclasses import replace
        public_items = {split: [replace(item, **{field: {} if field == 'data' else None
                                                for field in ('data', 'gold', 'case', 'messages') if field not in problem.public_fields})
                                for item in items] for split, items in public_items.items()}
        from .public_view import hide_dev_labels
        public_items['dev'] = [hide_dev_labels(item) for item in public_items['dev']]
        self.problem = PublicProblem(PublicSplits(public_items, self._sealed), lambda item: rendered[item.id],
                                     tuple(problem.elicitors), problem.budgets, problem.score, problem.cases, problem.public_fields, copy.deepcopy(problem.openings))
        self.tools = Tools(self)
        self.store = Scratch(self)
        self.result = None
        self._confirmation_result = None
        self._evaluation_cache = {}

    def _sealed(self):
        self.violations.append('attempted to read sealed confirm split')
        self._log('violation', {'message': self.violations[-1]})

    def _active(self):
        if self._closed:
            raise SessionClosed('session is closed after confirmation; the confirmed result is preserved')
        if self.violations:
            raise RuntimeError('session was invalidated by a sealed-split violation; start a new run')

    @property
    def committed(self):
        """Return an independent copy of the committed policy."""
        return copy.deepcopy(self._committed)

    @property
    def trajectory(self):
        """Return an independent copy of recorded events, each evaluation with its per-item `leaves`."""
        from .leaf_store import unpack_leaves
        return unpack_leaves(self._trajectory)

    @property
    def closed(self):
        """Whether confirmation has closed this session."""
        return self._closed

    def assert_baseline(self):
        """Reject leftover edits or a change to the baseline fingerprint."""
        if self._subject.stack():
            raise RuntimeError('baseline changed: edit stack is not empty: ' + str(self._subject.stack()))
        if self._subject.fingerprint() != self._baseline:
            raise RuntimeError('baseline changed: ' + _baseline_message(self._subject, self._baseline_state))

    @property
    def remaining(self):
        """Return unspent passes, or None for an unlimited budget."""
        return self._subject.meter.remaining

    @property
    def passes_used(self):
        """Return controller passes charged so far."""
        return self._subject.meter.used

    @property
    def model_info(self):
        """Public architecture dimensions for choosing read and edit sites."""
        return {key: getattr(self._subject, key) for key in ('n_layers', 'd_model', 'n_heads')}

    def problem_info(self):
        """Return public openings, target definitions and actual split pass costs."""
        from .task_description import problem_info
        return problem_info(self.problem, self._subject.meter.max_items_per_pass, self.remaining)

    def status(self):
        """Return public state, including after confirmation."""
        return dict(remaining=self.remaining, confirmed=bool(self.confirm_count), committed=self.committed,
                    closed=self.closed, invalidated=bool(self.violations))

    def items(self, split='practice'):
        """Return copied public practice or dev items; never expose confirm."""
        self._active()
        if split not in ('practice', 'dev'):
            raise ValueError('valid splits: practice, dev; confirm is sealed')
        rows = []
        for item in self.problem.items_by_split[split]:
            row = dict(id=item.id, group=item.group, prompt=self.problem.render(item))
            row.update({key: copy.deepcopy(getattr(item, key)) for key in self.problem.public_fields})
            rows.append(row)
        return rows

    def _log(self, action, args, result=None):
        event = dict(index=len(self._trajectory), action=action, args=json_value(args), result=json_value(result),
                     passes=self._subject.meter.used)
        from .records import scrub
        from .leaf_store import pack_leaves
        event = pack_leaves(scrub(event))     # each distinct leaf once per evaluation (leaf_store.py)
        json.dumps(event, allow_nan=False)
        self._trajectory.append(event)
        if self._trajectory_path:
            with self._trajectory_path.open('a') as stream:
                stream.write(json.dumps(event, sort_keys=True, allow_nan=False) + '\n')

    def _call(self, name, args):
        self._active()
        before = self._subject.meter.used
        try:
            args = resolve(args, self.store)
            c = get(name, 'tool')
            if name == 'reply.prefix':
                from .public_view import resolve_openings
                args = resolve_openings([dict(tool=name, args=args)], self.problem.openings)[0]['args']
            args = validate_args(c.schema, args, name)
            if c.kind == 'edit':
                result = {'tool': name, 'args': args}
            else:
                with self._subject.edited(*problem_context(self._subject, self._problem)):
                    result = _invoke(self._subject, {'tool': name, 'args': args},
                                     practice=self.items('practice') if c.practice_only else None, seed=self.seed)
            if c.kind == 'read' and self._subject.meter.used - before != c.cost:
                raise RuntimeError(f'{name}: declared {c.cost} passes but used {self._subject.meter.used-before}; fix cost')
        except Exception as exc:
            self._failed('call', {'name': name, 'args': args}, exc)
            raise
        json.dumps(json_value(result), allow_nan=False)
        self._log('call', {'name': name, 'args': args}, result)
        return result

    def _failed(self, action, args, exc):
        self._log(action, args, {'error': {'type': type(exc).__name__, 'message': str(exc)}})

    def tool_schemas(self):
        """Return backend-compatible function-calling schemas."""
        self._active()
        builtins()
        def wire(spec):
            spec = copy.deepcopy(spec)
            if spec.get('type') == 'object' and 'properties' in spec:
                spec['properties'] = {k: wire(v) for k, v in spec['properties'].items()}
                return spec
            if spec.get('type') in ('array', 'object'):
                wired = {'anyOf': [spec, {'type': 'object', 'properties': {'$ref': {'type': 'string'}},
                                          'required': ['$ref'], 'additionalProperties': False}]}
                if 'default' in spec:       # an optional list or object stays optional on the wire
                    wired['default'] = copy.deepcopy(spec['default'])
                return wired
            return spec
        return [dict(name=c.name, description=c.describe()['description'], input_schema=wire(c.schema))
                for c in COMPONENTS.values() if c.category == 'tool' and self._subject.backend in c.backends]

    def evaluate(self, policy, split='dev', reuse=False):
        """Score a candidate on practice or dev from the clean baseline."""
        self._active()
        self.assert_baseline()
        if split == 'confirm':
            self._sealed()
            raise SealedSplitError('confirm split is sealed; use session.commit() then session.confirm()')
        if split not in ('practice', 'dev'):
            raise ValueError('unknown split; valid names: practice, dev (confirm is sealed)')
        if isinstance(policy, (str, Path)):
            policy = load_policy(policy)
        from .public_view import resolve_openings
        policy = validate_policy(resolve_openings(resolve(policy, self.store), self.problem.openings), self._subject.backend)
        try:
            from .evaluation_cache import cached_evaluate
            result = (cached_evaluate(self, policy, split) if reuse else
                      evaluate_policy(self._subject, self._problem, policy, split))
            from .public_view import public_evaluation
            result = public_evaluation(result, split)
        except Exception as exc:
            self._failed('evaluate', {'policy': policy, 'split': split}, exc)
            raise
        self._log('evaluate', dict(policy=policy, split=split, **({'reuse': True} if reuse else {})), result)
        return result

    def commit(self, policy):
        """Validate and copy a policy, including an empty list for identity."""
        self._active()
        if isinstance(policy, (str, Path)):
            policy = load_policy(policy)
        from .public_view import resolve_openings
        self._committed = validate_policy(resolve_openings(resolve(policy, self.store), self.problem.openings), self._subject.backend)
        self._log('commit', {'policy': self.committed})

    def confirm(self):
        """Require commitment, close the session and run the sealed referee once."""
        self._active()
        self.assert_baseline()
        if self.committed is None:
            raise ValueError('commit a policy first; [] means no edit')
        self._closed = True
        self.confirm_count += 1
        # Sealed passes always belong to the referee, even for standalone sessions.
        from .subject import PassMeter
        controller_meter = self._subject.meter
        referee_meter = PassMeter(max_items_per_pass=controller_meter.max_items_per_pass)
        self._subject.meter = referee_meter
        try:
            self._confirmation_result = self._confirm_handler(self) if self._confirm_handler else evaluate_policy(self._subject, self._problem, self.committed, 'confirm')
        finally:
            self._subject.meter = controller_meter
        from .public_view import public_confirmation
        self.result = public_confirmation(self._confirmation_result)
        self.referee_meter = referee_meter
        self._log('confirm', {}, self.result)
        return self.result
