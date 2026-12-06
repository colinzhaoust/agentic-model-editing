"""Generate extension documentation from runtime signatures, schemas and dataclass fields.

Next read reference.py for the public interface.
"""
import inspect
from dataclasses import fields, is_dataclass
from .subject import Subject, PassMeter, Edit, Reply, Ref, LayerReads, PASS_DEFINITION
from .session import Session
from .problem_types import Baseline, Problem, PublicProblem, Item
from .stats import Arm, REQUIRED
from .params import Param
from .runner import CONFIG_KEYS

SECTIONS = ('subject', 'session', 'problem', 'policy', 'result', 'config', 'param')


def _class_reference(cls):
    lines = [f'### {cls.__name__}', '', inspect.getdoc(cls).splitlines()[0], '']
    if is_dataclass(cls):
        for field in fields(cls):
            lines.append(f'- `{field.name}`: `{field.type}`.')
    else:
        for name, annotation in getattr(cls, '__annotations__', {}).items():
            if not name.startswith('_'):
                lines.append(f'- `{name}`: `{annotation}`.')
    for name, method in inspect.getmembers(cls):
        if name.startswith('_'):
            continue
        if isinstance(method, property):
            lines.append(f'- `{name}`: {inspect.getdoc(method)}')
        elif inspect.isfunction(method):
            lines.append(f'- `{name}{inspect.signature(method)}`: {(inspect.getdoc(method) or "").splitlines()[0]}')
    return '\n'.join(lines)


def reference_section(name):
    """Render one named section of the public extension reference."""
    classes = dict(subject=[Subject, PassMeter, Edit, Reply, Ref, LayerReads], session=[Session],
                   problem=[Problem, PublicProblem, Item, Baseline], param=[Param], result=[Arm])
    lines = [f'## {name}', '']
    lines += [_class_reference(c) for c in classes.get(name, [])]
    if name == 'subject':
        lines += ['', PASS_DEFINITION, '', '`edit_residual(layer, op, vector, value)` changes each activation after `layer` along `vector`. What `value` means depends on `op`:', '',
                  '- `add`: a number. The activation gains `value * vector`; with `relative=True` the step is `value` times the activation norm, along the unit direction.',
                  '- `project_out`: not used; leave it as `None`. The component along the unit direction is removed.',
                  '- `scale_along`: a number. The component along the unit direction is multiplied by it: 0 removes it, 1 changes nothing, -1 reverses it.',
                  '- `clamp_along`: a pair `[lo, hi]` with `lo <= hi`. The component along the unit direction is clipped into that band.',
                  '', 'A wrong `value` raises `ValueError` when the edit is built, before any pass is spent.']
    if name == 'session':
        lines += ['', PASS_DEFINITION, '', 'Attributes: problem (public data), tools (validated calls), store (JSON scratch), seed (integer),',
                  'result (confirmation result), confirm_count (0 or 1), violations (sealed-access reasons).']
    if name == 'config':
        lines += ['JSON keys accepted before a run:', ''] + [f'- `{key}`' for key in CONFIG_KEYS]
        lines += ['', 'Components accept a name or {"name": name, "args": {...}}.',
                  'Subject keys: backend plus the selected backend factory’s typed settings; inspect ame describe BACKEND.',
                  'Defaults: toy.habit, grid.steer, paired.three_number, fake, budget=25, seed=0, max_items_per_pass=4096.']
    if name == 'result':
        lines += ['', 'Required result fields:', ''] + [f'- `{key}`' for key in REQUIRED]
        lines += ['', 'Arms contain scores, mean, ids, groups, cases and replies; only placebo and best_prompt may instead give reason.',
                  'Verdict contains means, comparisons (difference and interval), per_case, n_items, n_groups, min_groups, claim and claim_refused.',
                  'Components store name, version, source_sha256 and args. Subject stores backend, name, revision and config.',
                  'Passes store controller/referee counts and their purpose/batch_size receipts. Fingerprints store before/after.',
                  'Optional protected contains unedited/edit arms. UTC time and library_versions identify the execution environment.']
    if name == 'policy':
        lines += ['A policy is a list of {"tool": name, "args": {...}} edit steps; [] means identity.',
                  'A route is {"route": {"score": read_step, "threshold": number, "above": policy, "below": policy}}.',
                  'Branches may nest routes to any depth. comparator is gt (default), ge, lt, le or eq. missing chooses above, below, abstain, error (default), or a policy.',
                  'The route supplies prompts to the read step. Scratch refs resolve at commit; load_policy resolves $file relative to its containing file.']
    return '\n'.join(lines)


def reference_document():
    """Render the checked-in reference deterministically from the code."""
    import agentic_model_editing as ame
    aliases = dict(Elicitor='System text, a prompt-transform callable, or a Baseline (or a mapping of its fields).', Policy='List of edit steps.', Route='Nested route object.', Split='List of items.', Verdict='JSON-compatible referee verdict.')
    exports = '\n'.join('- `' + name + '`: ' + aliases.get(name, (inspect.getdoc(getattr(ame, name)) or 'Public alias.').splitlines()[0]) for name in ame.__all__)
    return '# Extension reference\n\nGenerated by `python scripts/generate_reference.py`; do not edit by hand.\n\n' + \
        '## Public imports\n\n' + exports + '\n\n' + '\n\n'.join(reference_section(s) for s in SECTIONS) + '\n\n```console\n# tested\name describe session\n```\n'
