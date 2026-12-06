r"""Validate nested policies and local parameter files; next read session.py.

What it does
------------
Choose an edit policy for each input using numeric read-outs and explicit thresholds. Nested branches form a decision tree whose leaves are edit steps, identity or abstention. For example, combine a passage-word classifier with an activation classifier to choose a visible reply opening.

Use it
------
The next example combines a text score, an activation score and a nested route. The text score spends no model passes; the activation read is cached for the batch. Only the first prompt receives the opening.

```python
# tested
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing.session import route_assignments
from agentic_model_editing import Item
subject = FakeSubject()
prompts = ['evidence signal B strength 2 habit', 'pressure signal A strength 8 neutral']
bow = {'tool': 'text.bow_score', 'args': {'vocabulary': ['evidence'], 'weights': [1.]}}
probe = {'tool': 'probe.linear_score', 'args': {'layer': 1,
         'mean': [0.] * 12, 'std': [1.] * 12, 'weights': [1.] + [0.] * 11}}
opening = [{'tool': 'reply.prefix', 'args': {'text': 'Answer: B'}}]
policy = {'route': {'score': bow, 'threshold': 0.7, 'above':
          {'route': {'score': probe, 'threshold': 0.5, 'comparator': 'lt',
                     'above': opening, 'below': [], 'missing': 'abstain'}},
          'below': [], 'missing': 'abstain'}}
leaves, readings = route_assignments(subject, policy, prompts, [Item(str(i), str(i)) for i in range(2)])
from agentic_model_editing.display import human; print('scores:', human(list(readings.values())))
print('openings:', [leaf[0]['args']['text'] if leaf else '(none)' for leaf in leaves])
print('model passes:', subject.meter.used)
```

Parameters
----------
Each route supplies score, threshold, above and below; comparator and missing are optional.

Placebo
-------
Shuffle complete leaf assignments among items while preserving the number assigned to each leaf. This asks whether the assignment to inputs matters beyond the mix of edits.

When not to use it
------------------
Do not choose thresholds using confirm labels or interpret a routed prefix as an unprompted reply. A null score needs a declared missing rule: abstention produces an empty reply, while an empty edit list still generates an ordinary reply.

Implementation notes
--------------------
1. A list contains edit calls; an object contains only route, with a read-only score call (`policy.py`, `validate_policy`, `validate_call`).
2. The default comparator is strict gt; ge, lt, le and eq are explicit alternatives (`session.py`, `route_assignments`).
3. Cache each distinct read call once per evaluation on the original prompts before edits; repeated branches reuse it (`session.py`, `route_assignments`).
4. Missing values default to error, or select above, below, abstain or another policy; nonfinite scores are invalid (`session.py`, `route_assignments`).
5. Generate each distinct leaf as a cohort and restore input order; an abstention is an empty Reply (`session.py`, `_generate_leaves`).

Reference
---------
ours; the decision-tree form our stored research policies use.

Our numbers
-----------
The replay measures the complete routed policy, not the isolated causal effect of a branch or classifier.
"""
import copy
import json
import math
from pathlib import Path
from .registry import get
from .params import validate_args

Policy = list
Route = dict
COMPARATORS = {'gt', 'ge', 'lt', 'le', 'eq'}


def load_policy(path):
    """Resolve $file recursively relative to its containing file, rejecting cycles."""
    def load(file, active):
        file = Path(file).resolve()
        if file in active:
            raise ValueError('cyclic $file: ' + file.name)
        return resolve_files(json.loads(file.read_text()), file.parent, active | {file})
    def resolve_files(value, directory, active):
        if isinstance(value, dict):
            if set(value) == {'$file'}:
                return load(directory / value['$file'], active)
            return {k: resolve_files(v, directory, active) for k, v in value.items()}
        if isinstance(value, list):
            return [resolve_files(v, directory, active) for v in value]
        return value
    return load(path, set())


def validate_policy(policy, backend=None):
    """Validate arbitrarily nested routes; missing may choose a branch or abstain."""
    if isinstance(policy, dict):
        if set(policy) != {'route'} or not isinstance(policy['route'], dict):
            raise ValueError('policy object must contain only route')
        r = policy['route']
        required = {'score', 'threshold', 'above', 'below'}
        if not required <= set(r) or set(r) - required - {'comparator', 'missing'}:
            raise ValueError('route needs score, threshold, above, below; optional comparator and missing')
        if type(r['threshold']) not in (int, float) or not math.isfinite(r['threshold']):
            raise ValueError('route.threshold must be a finite number')
        if r.get('comparator', 'gt') not in COMPARATORS:
            raise ValueError('route.comparator must be gt, ge, lt, le or eq')
        missing = r.get('missing', 'error')
        if isinstance(missing, (dict, list)):
            validate_policy(missing, backend)
        elif missing not in ('above', 'below', 'abstain', 'error'):
            raise ValueError('route.missing must be above, below, abstain, error or a policy')
        validate_call(r['score'], 'read', backend)
        validate_policy(r['above'], backend)
        validate_policy(r['below'], backend)
    elif isinstance(policy, list):
        for call in policy:
            validate_call(call, 'edit', backend)
    else:
        raise ValueError('policy must be a list of tool calls or a route object')
    return copy.deepcopy(policy)


def validate_call(call, kind, backend):
    """Check kind, arguments and backend before a policy spends any passes."""
    if not isinstance(call, dict) or set(call) - {'tool', 'args'} or 'tool' not in call:
        raise ValueError('tool call needs tool and optional args only')
    c = get(call['tool'], 'tool')
    if c.kind != kind:
        raise ValueError(f'{c.name}: policy needs a {kind} tool')
    if backend and backend not in c.backends:
        raise ValueError(f'{c.name}: backend {backend} unsupported; supported: {c.backends}')
    validate_args(c.schema, dict(call.get('args', {}), **({'prompts': []} if kind == 'read' else {})), c.name)


def placebo_policy(policy, rng, info=None):
    """Routes shuffle complete leaf assignments at evaluation time, preserving counts."""
    if isinstance(policy, dict):
        return copy.deepcopy(policy), []
    output, notes = [], []
    for call in policy:
        c = get(call['tool'], 'tool')
        args = validate_args(c.schema, call.get('args', {}), c.name)
        if c.placebo == 'random_direction':
            vec = args['vector']
            norm = math.sqrt(sum(x*x for x in vec))
            random_vec = [rng.gauss(0, 1) for _ in vec]
            length = math.sqrt(sum(x*x for x in random_vec)) or 1
            args['vector'] = [x * norm / length for x in random_vec]
        elif callable(c.placebo):
            args = c.placebo(copy.deepcopy(args), rng, info or {'n_layers': 4, 'n_heads': 2, 'd_model': 12})
        elif c.placebo == 'shuffle':
            notes.append(f'{c.name}: shuffle requires a routed policy')
        else:
            notes.append(f'{c.name}: {c.placebo_note}')
        output.append({'tool': c.name, 'args': args})
    return output, notes
