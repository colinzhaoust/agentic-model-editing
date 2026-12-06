"""Built-ins: docs/builtins/null.md, docs/builtins/grid.steer.md, docs/builtins/grid.route.md, docs/builtins/replay.md, docs/builtins/external.md, docs/builtins/fixed.md.

References are in each component docstring; next read catalogue.py.
"""
import json
import math
import sys
from typing import Union
from pathlib import Path
from ..params import Param
from ..registry import controller
from ..subject import BudgetExceeded


def contrasts(session):
    """Extract public practice contrast prompts for a steering direction."""
    items = session.problem.items_by_split['practice']
    selected = [i for i in items if i.data.get('trigger')]
    if not selected:
        selected = items[:max(1, len(items)//2)]
    positive = [i.data.get('contrast_positive', session.problem.render(i)) for i in selected]
    negative = [i.data.get('contrast_negative', session.problem.render(i)) for i in selected]
    return positive, negative


NO_DIRECTION = 'search.notes'


def no_direction(session, reason):
    """Warn once per session, on stderr and in the record's search notes, that steering was skipped."""
    if NO_DIRECTION in session.store:
        return
    items = session.problem.items_by_split['practice']
    absent = [f for f in ('contrast_positive', 'contrast_negative') if not any(f in i.data for i in items)]
    cause = ('practice items have no ' + ' / '.join(absent) if absent else
             'contrast_positive and contrast_negative give the same prompts or the same activations')
    message = (f'no steering direction: {cause}, so the fitted direction is zero; {reason}. Give each practice '
               'item two prompts that differ only in the behaviour to steer (docs/add-a-problem.md), or pass your own edit steps')
    session.store[NO_DIRECTION] = [message]
    print('warning: ' + message, file=sys.stderr)


def direction(session, layer):
    """Measure and normalize a public practice mean-difference direction; None when it is zero."""
    positive, negative = contrasts(session)
    if positive == negative:
        # Identical prompt lists cannot differ in any activation: skip the two reads.
        no_direction(session, 'skipped the steering candidates before spending a pass on them')
        return None
    vec = session.tools('read.mean_difference', positive=positive, negative=negative, layer=layer)
    norm = math.sqrt(sum(v*v for v in vec))
    if not norm:
        no_direction(session, f'skipped the steering candidates at layer {layer} after its two reads')
        return None
    return [v/norm for v in vec]


@controller('null', '1-A')
def null(session):
    r"""Choose the unedited model as the final policy. This gives a no-search reference that still runs confirmation and the required controls. For example, use null to establish the starting score before trying an edit controller.
    
    What it does
    ------------
    Choose the unedited model as the final policy. This gives a no-search reference that still runs confirmation and the required controls. For example, use null to establish the starting score before trying an edit controller.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing.backends.fake import FakeSubject
    from agentic_model_editing import PassMeter, Session
    session = Session(FakeSubject(meter=PassMeter(25)), get('toy.habit').call())
    get('null').call(session, **{})
    from agentic_model_editing.display import number; print('score:', number(session.result['mean']))
    print('policy:', 'route' if isinstance(session.committed, dict) else [step['tool'] for step in session.committed])
    ```
    
    Parameters
    ----------
    Generated from the registered signature and Param metadata.
    
    Placebo
    -------
    The referee compares unedited, shuffled or matched placebo, and the best prompt baseline. Missing controls are explicit and forbid a claim.
    
    When not to use it
    ------------------
    Do not call the null controller a matched random-edit placebo: it applies no edit at all. Its zero difference from the unedited arm cannot support a positive improvement claim.
    
    Implementation notes
    --------------------
    1. Commit identity as an empty list, with no model calls during search (`controllers/__init__.py`, `null`).
    2. Confirm once and close the session, using the referee meter for the controls (`session.py`, `Session.confirm`).
    
    Reference
    ---------
    ours
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    session.commit([])
    session.confirm()


@controller('grid.steer', '2-A')
def grid_steer(session, layers: list[int] = [1], doses: list[float] = [1., 4.]):
    r"""Search an ordered set of activation layers and direction strengths. Fit each direction on practice examples and select the candidate with the best development score. For example, compare two doses at one decoder block before committing one policy.
    
    What it does
    ------------
    Search an ordered set of activation layers and direction strengths. Fit each direction on practice examples and select the candidate with the best development score. For example, compare two doses at one decoder block before committing one policy.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing.backends.fake import FakeSubject
    from agentic_model_editing import PassMeter, Session
    session = Session(FakeSubject(meter=PassMeter(25)), get('toy.habit').call())
    get('grid.steer').call(session, **{})
    from agentic_model_editing.display import number; print('score:', number(session.result['mean']))
    print('policy:', 'route' if isinstance(session.committed, dict) else [step['tool'] for step in session.committed])
    ```
    
    Parameters
    ----------
    layers: Ordered zero-based decoder block indices to search; default [1] bounds trial work.
    doses: Ordered signed steering strengths to try on dev; default [1, 4].
    
    Placebo
    -------
    The referee compares unedited, shuffled or matched placebo, and the best prompt baseline. Missing controls are explicit and forbid a claim.
    
    When not to use it
    ------------------
    Do not promise a complete search when the budget cannot cover identity plus two fitting passes and one evaluation per dose at each layer. Exhaustion drops later doses of the current layer first, then all later layers; it keeps the best measured candidate. Never choose the grid or dose by inspecting confirm outcomes.
    
    Implementation notes
    --------------------
    1. Evaluate identity first; only a strict score improvement replaces it (`controllers/__init__.py`, `grid_steer`).
    2. Practice contrasts use contrast_positive and contrast_negative; absent fields fall back to the rendered prompt. When that leaves no difference the direction is zero: the search warns once, skips the steering candidates without spending a pass on them, and commits identity (`controllers/__init__.py`, `contrasts`, `direction`).
    3. Normalize each mean difference before scanning the caller-ordered doses and layers (`controllers/__init__.py`, `direction`, `grid_steer`).
    4. The default grid uses five search passes: identity, two contrast reads and two candidate evaluations (`controllers/__init__.py`, `grid_steer`).
    5. BudgetExceeded ends search and commits the current best, including identity when no improvement was found (`controllers/__init__.py`, `grid_steer`).
    
    Reference
    ---------
    ours
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    best, best_score = [], -1.
    try:
        best_score = session.evaluate([])['mean']
        for layer in layers:
            vec = direction(session, layer)
            for dose in doses if vec is not None else ():
                candidate = [{'tool': 'steer.add_direction', 'args': dict(vector=vec, layer=layer, dose=dose)}]
                score = session.evaluate(candidate)['mean']
                if score > best_score:
                    best, best_score = candidate, score
    except BudgetExceeded:
        pass
    session.commit(best)
    session.confirm()


@controller('grid.route', '2-A')
def grid_route(session, layer: int = 0, thresholds: list[float] = [], above: list[dict] = [], below: list[dict] = [],
               fit: str = Param('mean_difference', choices=['mean_difference', 'logistic', 'bow']), field: str = 'trigger', folds: int = Param(5, ge=2)):
    r"""Fit a binary activation classifier on practice examples and search decision thresholds on development examples. The chosen policy assigns one of two edit branches according to a residual score. For example, apply a direction only when a fitted classifier score exceeds a dev-selected threshold.
    
    What it does
    ------------
    Fit a binary activation classifier on practice examples and search decision thresholds on development examples. The chosen policy assigns one of two edit branches according to a residual score. For example, apply a direction only when a fitted classifier score exceeds a dev-selected threshold.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing.backends.fake import FakeSubject
    from agentic_model_editing import PassMeter, Session
    session = Session(FakeSubject(meter=PassMeter(25)), get('toy.habit').call())
    get('grid.route').call(session, **{})
    from agentic_model_editing.display import number; print('score:', number(session.result['mean']))
    print('policy:', 'route' if isinstance(session.committed, dict) else [step['tool'] for step in session.committed])
    ```
    
    Parameters
    ----------
    layer: Layer index; see Implementation notes for this component’s convention.
    thresholds: Ordered route cutoffs; an empty list uses the fitted threshold and its neighbors.
    above: Edit steps used when the probe score is strictly above the threshold.
    below: Edit steps used when the probe score is at or below the threshold.
    fit: mean_difference (default), logistic (one-based layer) or bow.
    field: Public binary practice label in item.data.
    folds: Whole-group folds for logistic or bow; the session seed determines assignment.
    
    Placebo
    -------
    Shuffle complete leaf assignments across items, preserving the count of every opening or edit. This tests whether the input-dependent assignment matters.
    
    When not to use it
    ------------------
    Do not use this controller without both binary practice classes in the trigger field: it commits identity. The default remains a mean-difference detector; logistic and bow use out-of-fold practice thresholds. Stored-policy replays do not establish that this search procedure works on real data.
    
    Implementation notes
    --------------------
    1. Start with identity and retain the first candidate on a tied dev score (`controllers/__init__.py`, `grid_route`).
    2. Read binary labels from the practice trigger field; fit a variance-adjusted direction (`controllers/__init__.py`, `grid_route`; `tools/__init__.py`, `fit_probe`).
    3. Use strict greater-than; default cutoffs are the fitted threshold and its two neighbors (`controllers/__init__.py`, `grid_route`).
    4. An omitted above branch fits a direction at block 1 from contrast_positive and contrast_negative and applies dose 4; without those practice fields the search warns once and commits identity before the probe fit. Specify branches for another experiment (`controllers/__init__.py`, `direction`, `default_branch`, `grid_route`).
    5. Exhaustion keeps the best measured candidate; the route placebo shuffles complete leaf assignments (`controllers/__init__.py`, `grid_route`; `session.py`, `evaluate_policy`).
    
    Reference
    ---------
    Programming Refusal with Conditional Activation Steering (CAST), for conditional activation steering; the threshold search and controller here are ours.
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    best, best_score = [], -1.
    try:
        best_score = session.evaluate([])['mean']
        items = session.problem.items_by_split['practice']
        labels = [i.data.get(field) for i in items]
        if set(labels) != {0, 1}:
            session.commit([])
            session.confirm()
            return
        positive, negative = contrasts(session)
        if not above and positive == negative:
            direction(session, 1)       # warns and reads nothing; the probe fit would be wasted too
        else:
            probe, readout = route_fit(session, items, labels, layer, fit, field, folds)
            above = above or default_branch(session)
            for threshold in (thresholds or [probe['threshold'], probe['threshold']-.1, probe['threshold']+.1]) if above else ():
                candidate = {'route': dict(score=readout,
                                           threshold=threshold, above=above, below=below)}
                score = session.evaluate(candidate)['mean']
                if score > best_score:
                    best, best_score = candidate, score
    except BudgetExceeded:
        pass
    session.commit(best)
    session.confirm()



def default_branch(session):
    """Steer along the practice contrast at block 1 with dose 4; None when no direction can be fitted."""
    vector = direction(session, 1)
    return None if vector is None else [{'tool': 'steer.add_direction', 'args': dict(vector=vector, layer=1, dose=4.)}]


def route_fit(session, items, labels, layer, fit, field, folds):
    """Convert fitted training output into a deployable route score call."""
    if fit == 'mean_difference':
        probe = session.tools('probe.fit_mean_difference', prompts=[session.problem.render(i) for i in items], labels=list(map(int, labels)), layer=layer)
        readout = dict(tool='probe.score', args=dict(vector=probe['vector'], layer=layer))
    elif fit == 'logistic':
        probe = session.tools('probe.fit_logistic', layer=layer, field=field, folds=folds)
        readout = dict(tool='probe.linear_score', args=dict(layer=layer, **{k: probe[k] for k in ('weights', 'bias', 'mean', 'std')}))
    else:
        probe = session.tools('text.fit_bow', field=field, folds=folds)
        readout = dict(tool='text.bow_score', args={k: probe[k] for k in ('weights', 'bias', 'vocabulary', 'field')})
    return probe, readout


def replay_example(subject, problem, directory):
    """Build a small replay fixture for the generic controller checker."""
    from ..session import Session
    source = Session(subject, problem, trajectory=Path(directory)/'source.jsonl')
    null(source)
    return {'path': str(Path(directory)/'source.jsonl')}


@controller('replay', '1-A', checker_setup=replay_example)
def replay(session, path: str):
    r"""Repeat the recorded actions of a framework session and compare each returned value. This checks whether the same data, component versions and settings reproduce the earlier interaction. For example, replay a trajectory containing a read, an evaluation and a committed edit.
    
    What it does
    ------------
    Repeat the recorded actions of a framework session and compare each returned value. This checks whether the same data, component versions and settings reproduce the earlier interaction. For example, replay a trajectory containing a read, an evaluation and a committed edit.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing.backends.fake import FakeSubject
    from agentic_model_editing import PassMeter, Session
    session = Session(FakeSubject(meter=PassMeter(25)), get('toy.habit').call())
    from pathlib import Path
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as directory:
        path = Path(directory) / 'trajectory.jsonl'
        first = Session(FakeSubject(), get('toy.habit').call(), trajectory=path)
        get('null').call(first)
        get('replay').call(session, path=str(path))
    from agentic_model_editing.display import number; print('score:', number(session.result['mean']))
    print('policy:', 'route' if isinstance(session.committed, dict) else [step['tool'] for step in session.committed])
    ```
    
    Parameters
    ----------
    path: Path to the original framework trajectory JSONL.
    
    Placebo
    -------
    The referee compares unedited, shuffled or matched placebo, and the best prompt baseline. Missing controls are explicit and forbid a claim.
    
    When not to use it
    ------------------
    Do not use this controller to import an unrelated research harness: use the stored-run replay example and importer for that format. A framework trajectory needs its original result record and matching bindings when run through the runner.
    
    Implementation notes
    --------------------
    1. Read trajectory JSON lines and dispatch only recognized session actions (`controllers/__init__.py`, `replay`).
    2. The runner checks source hashes, arguments, data, settings and seed before replay (`runner.py`, `_replay_check`).
    3. Compare every recorded result; confirmation is allowed only once (`controllers/__init__.py`, `replay`; `session.py`, `Session.confirm`).
    
    Reference
    ---------
    ours
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    from ..leaf_store import read_events
    for event in read_events(path):      # per-item leaves, whether the file stores them so or once per evaluation
        action, args = event['action'], event['args']
        try:
            if action == 'call':
                result = session.tools(args['name'], **args['args'])
            elif action == 'evaluate':
                result = session.evaluate(**args)
            elif action == 'commit':
                result = session.commit(**args)
            elif action == 'store':
                session.store[args['key']] = args['value']
                result = None
            elif action == 'store_delete':
                del session.store[args['key']]
                result = None
            elif action == 'confirm':
                result = session.confirm()
            else:
                raise ValueError(f'replay: unsupported action {action}')
        except Exception as exc:
            if not isinstance(event.get('result'), dict) or 'error' not in event['result']:
                raise
            result = {'error': {'type': type(exc).__name__, 'message': str(exc)}}
        from ..session import json_value
        if json_value(result) != event['result']:
            raise ValueError(f"replay: result mismatch at event {event['index']}; use the original seed, config and component versions")


@controller('external', '1-A')
def external(session):
    r"""Provide a controller entry point for an interactive client. A client uses the session protocol to read public examples, try policies, commit a choice and request confirmation. For example, an agent can send evaluate and commit requests through ame serve.
    
    What it does
    ------------
    Provide a controller entry point for an interactive client. A client uses the session protocol to read public examples, try policies, commit a choice and request confirmation. For example, an agent can send evaluate and commit requests through ame serve.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing.backends.fake import FakeSubject
    from agentic_model_editing import PassMeter, Session
    session = Session(FakeSubject(meter=PassMeter(25)), get('toy.habit').call())
    get('external').call(session, **{})
    from agentic_model_editing.display import number; print('score:', number(session.result['mean']))
    print('policy:', 'route' if isinstance(session.committed, dict) else [step['tool'] for step in session.committed])
    ```
    
    Parameters
    ----------
    Generated from the registered signature and Param metadata.
    
    Placebo
    -------
    The referee compares unedited, shuffled or matched placebo, and the best prompt baseline. Missing controls are explicit and forbid a claim.
    
    When not to use it
    ------------------
    Do not select external with ame run expecting it to launch an agent: its direct-call fallback commits identity. Use ame serve for an interactive loop, and stop sending actions after confirmation closes the session.
    
    Implementation notes
    --------------------
    1. The direct-call body commits an empty policy and confirms (`controllers/__init__.py`, `external`).
    2. Interactive actions are parsed one JSON line at a time (`serve.py`, `serve`).
    3. Only practice and dev items are exposed to the client; confirm runs the sealed handler (`session.py`, `Session.confirm`).
    
    Reference
    ---------
    ours
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    session.commit([])
    session.confirm()


@controller('fixed', '1-A', example={'policy': []})
def fixed(session, policy: Union[list, dict, str]):
    r"""Commit a supplied policy without searching for a better one. Confirmation still evaluates the policy and its controls on held-out items. For example, pass a saved route policy to compare it with the unedited model.
    
    What it does
    ------------
    Commit a supplied policy without searching for a better one. Confirmation still evaluates the policy and its controls on held-out items. For example, pass a saved route policy to compare it with the unedited model.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing.backends.fake import FakeSubject
    from agentic_model_editing import PassMeter, Session
    session = Session(FakeSubject(meter=PassMeter(25)), get('toy.habit').call())
    get('fixed').call(session, **{'policy': []})
    from agentic_model_editing.display import number; print('score:', number(session.result['mean']))
    print('policy:', 'route' if isinstance(session.committed, dict) else [step['tool'] for step in session.committed])
    ```
    
    Parameters
    ----------
    policy: Edit list, nested route, or policy-file path resolved before commitment.
    
    Placebo
    -------
    The referee compares unedited, shuffled or matched placebo, and the best prompt baseline. Missing controls are explicit and forbid a claim.
    
    When not to use it
    ------------------
    Do not use a fixed-policy replay as evidence that a controller discovered the policy within the stated budget. Parameters chosen on confirm data remain contaminated even when this controller spends zero search passes.
    
    Implementation notes
    --------------------
    1. Accept a list of edit steps, a nested route, or a policy filename (`controllers/__init__.py`, `fixed`).
    2. Resolve file references before validating and copying the policy (`policy.py`, `load_policy`; `session.py`, `Session.commit`).
    3. Spend zero controller passes; confirmation uses a separate referee meter (`session.py`, `Session.confirm`).
    
    Reference
    ---------
    ours
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    session.commit(policy)
    session.confirm()

from . import openings
