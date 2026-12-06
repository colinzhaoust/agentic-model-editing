"""Generate component pages from their docstrings; next read docs/catalogue.md."""
import inspect
import json
from pathlib import Path
import re
from .registry import COMPONENTS, builtins, get
from .display import human, number

HEADINGS = ('What it does', 'Use it', 'Parameters', 'Placebo', 'When not to use it',
            'Implementation notes', 'Reference', 'Our numbers')


def sections(component):
    """Require all shared headings in order; refuse incomplete component documentation."""
    text = inspect.getdoc(component.fn) or ''
    parts = re.split(r'^(' + '|'.join(map(re.escape, HEADINGS)) + r')\n-+\n', text, flags=re.M)
    names = parts[1::2]
    if tuple(names) != HEADINGS:
        raise ValueError(component.name + ': missing or reordered docstring sections')
    return dict(zip(names, parts[2::2]))


def toy_example(name):
    """Execute one deterministic example on the toy backend and return compact JSON."""
    from .backends.fake import FakeSubject
    from .checks import sample_args
    from .problem_types import Item
    from .subject import Reply
    from .session import Session
    from .stats import Arm
    c, subject = get(name), FakeSubject()
    if c.category == 'tool':
        value = (Session(subject, get('toy.habit').call()).tools(c.name, **sample_args(c, subject))
                 if c.practice_only else c.call(subject, **sample_args(c, subject)))
        if c.kind == 'edit':
            with subject.edited(*(value if isinstance(value, list) else [value])):
                value = [r.text for r in subject.generate(['signal B strength 2 habit'])]
    elif c.category == 'backend':
        value = c.schema['required']
    elif c.category == 'problem':
        value = {k: len(v) for k, v in c.call(**(c.example or {})).items_by_split.items()}
    elif c.category == 'grader':
        value = c.call(Item('sample','group',{'credited_aliases':['Amber']},'Amber'), Reply('Amber'))
    elif c.category == 'referee':
        value = c.call({k:Arm([1.]*30) for k in ('unedited','edit','placebo','best_prompt')}, [str(i) for i in range(30)])['claim']
    elif c.category == 'controller':
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            problem = get('toy.habit').call()
            args = dict(c.example or {})
            if c.checker_setup:
                args.update(c.checker_setup(subject, problem, directory))
            session = Session(subject, problem)
            c.call(session, **args)
            value = session.result['mean']
    else:
        value = c.call('Hello')
    return human(value, vectors=c.name in ('read.residual', 'read.mean_difference', 'probe.fit_mean_difference'))


def builtin_components():
    """List only packaged components, ignoring user plugins."""
    builtins()
    package = Path(__file__).parent.resolve()
    return sorted((c for c in COMPONENTS.values() if package in Path(inspect.getsourcefile(c.fn)).resolve().parents), key=lambda c:c.name)


def default_text(spec):
    """A default in words: `required`, `none`, `empty text`, `empty list`, or the value itself in code font."""
    if 'default' not in spec:
        return 'required'
    value = spec['default']
    if value is None:
        return 'none'
    if value in ('', [], {}):
        return {str: 'empty text', list: 'empty list', dict: 'empty object'}[type(value)]
    if isinstance(value, str):
        return '`' + value + '`'
    return '`' + json.dumps(value) + '`'


def bounds_text(spec):
    """Bounds and choices in words: `>= 0`, `-20 to 20`, `one of a, b`; empty when there are none."""
    low, high, choices = spec.get('minimum'), spec.get('maximum'), spec.get('enum')
    words = []
    if low is not None and high is not None:
        words.append(f'{low} to {high}')
    elif low is not None:
        words.append(f'>= {low}')
    elif high is not None:
        words.append(f'<= {high}')
    if choices:
        words.append(('only ' if len(choices) == 1 else 'one of ') + ', '.join('`' + str(c) + '`' for c in choices))
    return '; '.join(words)


def parameters(component):
    """Render strict input schema defaults and bounds in words, without duplicating signatures."""
    lines = ['parameter | type | default | bounds / choices | meaning', '--- | --- | --- | --- | ---']
    for name, spec in component.schema['properties'].items():
        type_name = spec.get('type', ' / '.join(s.get('type','any') for s in spec.get('anyOf',[])))
        lines.append(f"{name} | {type_name} | {default_text(spec)} | {bounds_text(spec)} | {spec.get('description', name.replace('_',' '))}")
    return '\n'.join(lines) if len(lines)>2 else 'No configurable parameters.'


def example_outputs(text):
    """Execute docstring Python examples and place their actual stdout beside them."""
    import io
    from contextlib import redirect_stdout
    def render(match):
        code = match.group(1)
        output = io.StringIO()
        with redirect_stdout(output):
            exec(compile(code, '<component example>', 'exec'), {})
        return match.group(0) + '\n\n```text\n' + output.getvalue().rstrip() + '\n```'
    return re.sub(r'```python\n(.*?)```', render, text, flags=re.S)


def replay_numbers(name, directory=None):
    """Show every observed full-policy replay exercising this component."""
    directory = Path(directory) if directory else Path(__file__).resolve().parents[2]/'results/replays'
    rows = []
    for path in sorted(directory.glob('*.json')):
        row = json.loads(path.read_text())
        if name not in row.get('components_exercised', []) or row.get('generation_settings', {}).get('backend') == 'fake':
            continue
        base, policy = row['arms']['unedited'], row['arms']['frozen']
        comparison = row['paired_difference']
        interval = comparison.get('interval')
        ci = '[' + ', '.join(number(v) for v in interval) + ']' if interval is not None else 'not supplied'
        same, total = base['identical_credit']+policy['identical_credit'], base['n']+policy['n']
        model = row['model_name'] + ' @ ' + (row.get('model_revision') or 'unknown revision')
        rows.append(f"{path.stem} | {model} | {policy['n']} | {number(base['framework_score'])} | "
                    f"{number(policy['framework_score'])} | {number(comparison['difference'], signed=True)} {ci} | "
                    f"reproduces a stored run: {same} of {total} credits identical; acceptance {'pass' if row['passed'] else 'fail'}")
    if not rows:
        return 'No stored-policy replay exercising this component is published.'
    return '\n'.join(['replay | model | n | unedited score | policy score | paired difference [95% interval] | reproduction',
                       '--- | --- | --- | --- | --- | --- | ---'] + rows + ['',
                       'Counts combine the unedited and frozen-policy arms. See [published records](../../results/LAYOUT.md) for provenance; these are policy measurements, not component ablations.'])



def doctor_numbers(name, directory=None):
    """Show backend checks relevant to a tool without claiming a component ablation."""
    prefixes = {
        'read.residual': ('read_residual ', 'residual padding'),
        'read.logits': ('read_logits ', 'logits padding'),
        'steer.add_direction': ('add ', 'relative short vector '),
        'steer.project_out': ('project_out ',), 'steer.scale_along': ('scale_along ',),
        'head.scale': ('head ',), 'decode.bias_tokens': ('bias ',),
        'prompt.system': ('system ',), 'reply.prefix': ('prefix ',),
        'weights.remove_direction': ('weight edit',),
    }.get(name, ())
    directory = Path(directory) if directory else Path(__file__).resolve().parents[2]/'results/model_checks'
    rows = []
    for path in sorted(directory.rglob('*.json')):
        row = json.loads(path.read_text())
        checks = [c for c in row.get('checks', []) if c['name'].startswith(prefixes)]
        if checks:
            rows.append(row['model_name'] + ' @ ' + (row.get('model_revision') or 'unknown revision') + ' | ' +
                        '; '.join(c['name'] + ': ' + c['status'] for c in checks))
    if not rows:
        return ''
    return '\n'.join(['The doctor measured the backend operations used by this tool. These checks establish operation and restoration on the recorded inputs, not an isolated score gain or a component-level checker result.', '',
                      'model and revision | backend checks', '--- | ---'] + rows)


def component_page(name, parts, title, parameter_text):
    """Render shared sections while retaining component-specific docstring prose."""
    page = [f'# {name}', '', title, '']
    for heading in HEADINGS:
        page += ['## ' + heading, '']
        if heading == 'Parameters':
            text = parameter_text
        elif heading == 'Use it':
            text = example_outputs(parts[heading].strip())
        elif heading == 'Our numbers':
            text = '\n\n'.join(part for part in (parts[heading].strip(), doctor_numbers(name), replay_numbers(name), benchmark_numbers(name)) if part)
        else:
            text = parts[heading].strip()
        page += [text, '']
    return '\n'.join(page)


def documents():
    """Return relative Markdown paths and deterministic generated contents."""
    output, rows = {}, ['# Built-in catalogue', '',
                        'Generated from the registry, component docstrings and `results/`. Replay rows measure whole policies; doctor rows check backend operations. See [model checks](models.md) for the recorded models and revisions.', '',
                        STATUS_NOTE, '',
                        'kind | config name | version | source | page | reference | status', '--- | --- | --- | --- | --- | --- | ---']
    package = Path(__file__).parent
    for c in builtin_components():
        parts = sections(c)
        source = Path(inspect.getsourcefile(c.fn)).relative_to(package).as_posix()
        link = '../src/agentic_model_editing/' + source
        status = real_model_status(c)
        rows.append(f"{c.category} | `{c.name}` | {c.version} | [source]({link}) | [page](builtins/{c.name}.md) | {parts['Reference'].strip()} | {status}")
        title = f'[{c.category} source](../{link}) · function `{c.fn.__name__}` · version {c.version}'
        output['docs/builtins/' + c.name + '.md'] = component_page(c.name, parts, title, parameters(c))
    from types import SimpleNamespace
    from . import policy
    parts = sections(SimpleNamespace(fn=policy, name='route'))
    output['docs/builtins/route.md'] = component_page('route', parts,
        '[policy source](../../src/agentic_model_editing/policy.py) · `validate_policy`', parts['Parameters'].strip())
    rows += ['', '## Graders', '', 'Graders turn an item and reply into bounded credit. See [add a grader](add-a-grader.md), [answer_line_alias](builtins/answer_line_alias.md), [contains_alias](builtins/contains_alias.md), [exact_match](builtins/exact_match.md) and [math.final_number](builtins/math.final_number.md).', '', '## Backends', '', 'Backends construct subjects through registered factories. See [add a backend](add-a-backend.md).', '', 'The [route / decision-tree policy](builtins/route.md) composes read-outs and edit tools; it is a policy format rather than a registered controller.', '',
             '```console', '# tested', 'ame list', '```', '']
    output['docs/catalogue.md'] = '\n'.join(rows)
    return output


# Built-ins known never to have run on a real model, with the reason. A stored real-model record of one of them
# takes precedence: its status then names that record. Remove a name here when its record is added.
NEVER_ON_A_REAL_MODEL = {
    'weights.remove_direction': 'added in 0.8.0; no real-model run of it is recorded',
    'fake': 'the toy backend',
}
STATUS_NOTE = ('Status says whether a component has run on a real model. "Run on a real model" names a stored replay or '
               'search benchmark that exercised it; "its backend operation run on a real model by the doctor" names a '
               'doctor check of the operation the tool uses, not of the tool; "no stored replay" means no such record '
               'is published, though the component may have run on a real model; "never run on a real model" says why '
               'it has not.')


def real_model_records(component, root=None):
    """Repository paths of stored real-model records that exercised a component: replays, benchmarks, doctor checks."""
    root = Path(root) if root else Path(__file__).resolve().parents[2]
    found = []
    for path in sorted((root/'results/replays').glob('*.json')):
        row = json.loads(path.read_text())
        if component.name in row.get('components_exercised', []) and row.get('generation_settings', {}).get('backend') != 'fake':
            found.append(path)
    for path in sorted((root/'results/benchmarks').glob('*.json')):
        row = json.loads(path.read_text())
        real = row.get('benchmark', {}).get('evidence') != 'synthetic' and not row.get('error')
        used = component.name in row.get('components_exercised', []) or row.get('subject', {}).get('backend') == component.name
        if real and used:
            found.append(path)
    if doctor_numbers(component.name, root/'results/model_checks') or component.name == 'hf':
        found += sorted((root/'results/model_checks').rglob('*.json'))
    return [path.relative_to(root).as_posix() for path in found]


def real_model_status(component, root=None):
    """The catalogue's status: run on a real model (with a record), never run on one (with why), or no stored replay."""
    records = real_model_records(component, root)
    if records:
        more = f' and {len(records) - 1} more' if len(records) > 1 else ''
        what = ('its backend operation run on a real model by the doctor' if all(r.startswith('results/model_checks/') for r in records)
                else 'run on a real model')
        return f'{what}; record: [{records[0]}](../{records[0]}){more}'
    if component.name in NEVER_ON_A_REAL_MODEL:
        return 'never run on a real model: ' + NEVER_ON_A_REAL_MODEL[component.name]
    return 'no stored replay'


def benchmark_numbers(name, directory=None):
    """Show searches using the component, including trials, losses and refusals."""
    from .benchmark_records import render
    directory = Path(directory) if directory else Path(__file__).resolve().parents[2]/'results/benchmarks'
    return render(directory, component=name).strip()
