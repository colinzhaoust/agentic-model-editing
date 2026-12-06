"""Problem data and a deliberately small controller-visible view.

Next read reference.py for the public interface.
"""
from dataclasses import dataclass, field
from typing import Callable, Union


@dataclass(frozen=True)
class Item:
    """One identified question, its bootstrap group, public data and optional gold reply."""
    id: str
    group: str
    data: dict = field(default_factory=dict)
    gold: str = None
    case: str = None
    messages: object = None


Split = list


@dataclass(frozen=True)
class Baseline:
    """One prompt baseline: a system text, a prompt transform, and switches that hold for its arm only."""
    system: str = None
    transform: Callable = None
    decoding: dict = field(default_factory=dict)
    chat_template: dict = field(default_factory=dict)


Elicitor = Union[str, Callable[[str], str], Baseline, dict]
BASELINE_KEYS = ('system', 'transform', 'decoding', 'chat_template')


def baseline_of(value, name='prompt baseline'):
    """Read an elicitor as a Baseline: a system text, a prompt transform, a Baseline, or a mapping of its fields.

    `decoding` is merged over the problem's decoding and `chat_template` over the problem's chat-template
    arguments, both for that baseline's arm only. An unknown key or a field of the wrong type is a ValueError.
    """
    from .subject import template_arguments
    if isinstance(value, str):
        return Baseline(system=value)
    if isinstance(value, dict):
        unknown = sorted(set(value) - set(BASELINE_KEYS))
        if unknown:
            raise ValueError(f'{name}: unknown keys {unknown}; allowed: {", ".join(BASELINE_KEYS)}')
        value = Baseline(**value)
    elif callable(value):
        return Baseline(transform=value)
    if not isinstance(value, Baseline):
        raise ValueError(f'{name}: expected a system text, a prompt transform, a Baseline or a mapping of its fields')
    if value.system is not None and not isinstance(value.system, str):
        raise ValueError(f'{name}: system must be text')
    if value.transform is not None and not callable(value.transform):
        raise ValueError(f'{name}: transform must be a function from a prompt to a prompt')
    for key in ('decoding', 'chat_template'):
        template_arguments(getattr(value, key), f'{name}: {key}')
    return value


@dataclass
class Problem:
    """Split items, rendering, grading, elicitors and generation settings for an experiment."""
    items_by_split: dict
    render: Callable
    grade: Callable
    elicitors: dict = field(default_factory=dict)
    cases: object = None
    budgets: tuple = (25, 50, 100)
    score: str = 'mean'
    elicitors_note: str = ''
    max_new_tokens: int = 64
    decoding: dict = field(default_factory=dict)
    stop: tuple = ()
    public_fields: tuple = ('data', 'gold', 'case', 'messages')
    openings: dict = field(default_factory=dict)
    protected_cases: tuple = ()
    chat_template: dict = field(default_factory=dict)

    def __post_init__(self):
        if set(self.items_by_split) != {'practice', 'dev', 'confirm'}:
            raise ValueError('problem needs practice, dev and confirm splits')
        if self.score not in ('mean', 'mean_over_cases'):
            raise ValueError('score must be mean or mean_over_cases')
        errors = setting_errors(self)
        if errors:
            raise ValueError('; '.join(errors))


class SealedSplitError(RuntimeError):
    """A controller attempted to access the sealed confirmation split."""
    pass


class PublicSplits(dict):
    """A mapping containing only public splits and a persistent violation callback."""
    def __init__(self, data, violation):
        super().__init__(data)
        self._violation = violation

    def __getitem__(self, key):
        if key == 'confirm':
            self._violation()
            raise SealedSplitError('confirm split is sealed; use session.commit() then session.confirm()')
        return super().__getitem__(key)

    def get(self, key, default=None):
        """Find a registered component or report nearby names and plugin loading help."""
        if key == 'confirm':
            return self[key]
        return super().get(key, default)


@dataclass(frozen=True)
class PublicProblem:
    """Controller-visible practice and dev data, scoring description and budgets."""
    items_by_split: dict
    render: Callable
    elicitors: tuple
    budgets: tuple
    score: str = 'mean'
    cases: object = None
    public_fields: tuple = ('data', 'gold', 'case', 'messages')
    openings: dict = field(default_factory=dict)


def setting_errors(problem):
    """Collect errors in the generation settings: decoding, chat-template arguments and every prompt baseline."""
    from .subject import template_arguments
    errors = []
    for label, check in [('decoding', lambda: template_arguments(problem.decoding, 'decoding')),
                         ('chat_template', lambda: template_arguments(problem.chat_template, 'chat_template'))] + \
                        [(name, lambda name=name, value=value: baseline_of(value, f'prompt baseline {name}'))
                         for name, value in problem.elicitors.items()]:
        try:
            check()
        except ValueError as exc:
            errors.append(str(exc))
    return errors


def structural_errors(problem, min_groups=30):
    """Collect split, identifier and JSON errors without spending model passes."""
    import json
    from dataclasses import asdict
    errors, ids, groups = [], set(), set()
    for split, items in problem.items_by_split.items():
        if not items:
            errors.append(f'{split}: expected nonempty items')
        current = set()
        for item in items:
            if item.id in ids:
                errors.append(f'{split}: duplicate item id {item.id}')
            ids.add(item.id)
            current.add(item.group)
            try:
                json.dumps(asdict(item), allow_nan=False)
            except (TypeError, ValueError):
                errors.append(f'{split}/{item.id}: item must be JSON-serialisable')
        if current & groups:
            errors.append(f'{split}: groups overlap other splits: {sorted(current & groups)}')
        groups.update(current)
    n = len({i.group for i in problem.items_by_split['confirm']})
    if n < min_groups:
        errors.append(f'too few groups: {n} < {min_groups} (confirm groups against the referee floor); '
                      'add groups, or try the problem with --limit N, a trial that cannot claim')
    labels = {i.case for items in problem.items_by_split.values() for i in items} | set(problem.cases or ())
    unknown = [c for c in problem.protected_cases if c not in labels]
    if unknown:
        errors.append(f'protected_cases names no case of this problem: {unknown}')
    if not problem.elicitors and not problem.elicitors_note:
        errors.append('no elicitors: provide elicitors_note explaining the absent prompt baseline')
    if type(problem.max_new_tokens) is not int or problem.max_new_tokens < 1:
        errors.append('max_new_tokens must be a positive integer')
    return errors + setting_errors(problem)
