"""Load verified JSONL problems and score external replies; next read runner.py."""
import copy
import hashlib
import json
import re
import math
from pathlib import Path
from .chat import messages_of
from .problem_types import Baseline, Item, Problem
from .registry import get, Component
from .subject import Reply
from .stats import mean_score, paired_interval


def read_jsonl(path):
    """Read nonblank JSON lines with a line number on malformed rows."""
    rows = []
    for number, line in enumerate(Path(path).read_text().split('\n'), 1):      # only a newline ends a row: text may hold U+2028
        if line.strip():
            try:
                rows.append(json.loads(line))
            except ValueError as exc:
                raise ValueError(f'{Path(path).name}:{number}: invalid JSON') from exc
    return rows


def _item(row, mapping):
    mapped = dict(row)
    for target, source in mapping.items():
        if source not in row:
            raise ValueError('field_mapping.' + target + ': missing ' + source)
        mapped[target] = row[source]
    for key in ('id', 'group'):
        if not isinstance(mapped.get(key), str) or not mapped[key]:
            raise ValueError(key + ': expected nonempty string')
    messages = mapped.get('messages')
    if messages is not None:
        messages_of(messages)
    elif not isinstance(mapped.get('prompt'), str):
        raise ValueError('row needs messages or prompt')
    return Item(mapped['id'], mapped['group'], mapped, mapped.get('gold'), mapped.get('case'), messages)


SWITCHES = ('decoding', 'chat_template')


def _prompt_part(name, spec):
    """The part of a baseline that changes the prompt: a system text or a prompt transform."""
    if set(spec) == {'system'} and isinstance(spec['system'], str):
        return spec['system']
    if set(spec) == {'insert_before_final'} and isinstance(spec['insert_before_final'], str):
        return lambda prompt, text=spec['insert_before_final']: _insert_before_final(prompt, text)
    if set(spec) == {'demonstrations'}:
        messages_of(spec['demonstrations'])
        return lambda prompt, history=copy.deepcopy(spec['demonstrations']): _prepend_history(prompt, history)
    if set(spec) <= {'transform', 'args'} and 'transform' in spec:
        component = get(spec['transform'], 'transform')
        args = spec.get('args', {})
        return lambda prompt, c=component, a=args: c.call(prompt, **a)
    raise ValueError('prompt_baselines.' + name + ': expected system or registered transform; a baseline is a system '
                     'text, or an object with one of system, insert_before_final, demonstrations or transform (with '
                     'args), and optionally decoding and chat_template')


def _baselines(specs):
    """Read each named baseline; one that carries decoding or chat_template becomes a Baseline with those switches."""
    result = {}
    for name, spec in specs.items():
        if isinstance(spec, str):
            result[name] = spec
            continue
        if not isinstance(spec, dict) or not spec:
            raise ValueError('prompt_baselines.' + name + ': expected a system text or a nonempty object')
        switches = {key: spec[key] for key in SWITCHES if key in spec}
        rest = {key: value for key, value in spec.items() if key not in SWITCHES}
        part = _prompt_part(name, rest) if rest else None
        if not switches:
            result[name] = part
            continue
        for key, value in switches.items():
            if not isinstance(value, dict):
                raise ValueError(f'prompt_baselines.{name}.{key}: expected an object')
        result[name] = Baseline(system=part if isinstance(part, str) else None, transform=part if callable(part) else None,
                                **copy.deepcopy(switches))
    return result


def load_problem(path):
    """Verify every declared file before constructing a problem or loading a model."""
    path = Path(path)
    spec = json.loads(path.read_text())
    allowed = {'name', 'version', 'splits', 'field_mapping', 'grader', 'prompt_baselines', 'elicitors_note',
               'cases', 'score', 'max_new_tokens', 'decoding', 'chat_template', 'data_card', 'openings', 'protected_cases'}
    if set(spec) - allowed:
        raise ValueError('problem file: unknown fields ' + str(sorted(set(spec) - allowed)))
    for key in ('name', 'version', 'splits', 'grader', 'data_card'):
        if key not in spec:
            raise ValueError('problem file: missing ' + key)
    if not isinstance(spec['name'], str) or not re.fullmatch(r'[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)*', spec['name']):
        raise ValueError('problem.name: invalid name')
    if not isinstance(spec['version'], str) or not re.fullmatch(r'[1-9][0-9]*-[A-Za-z0-9]+', spec['version']):
        raise ValueError('problem.version: expected N-X')
    card = spec['data_card']
    for key in ('source', 'licence', 'revision', 'counts', 'sha256'):
        if key not in card:
            raise ValueError('data_card.' + key + ' is required')
    if set(spec['splits']) != {'practice', 'dev', 'confirm'}:
        raise ValueError('splits must contain practice, dev, confirm')
    splits = {}
    for split, filename in spec['splits'].items():
        file = path.parent / filename
        checksum = hashlib.sha256(file.read_bytes()).hexdigest()
        if card['sha256'].get(filename) != checksum:
            raise ValueError('data_card.sha256 mismatch: ' + filename)
        rows = read_jsonl(file)
        if card['counts'].get(split) != len(rows):
            raise ValueError('data_card.counts mismatch: ' + split)
        splits[split] = [_item(row, spec.get('field_mapping', {})) for row in rows]
    grader = spec['grader']
    grader = {'name': grader} if isinstance(grader, str) else grader
    c = get(grader['name'], 'grader')
    from .params import validate_args
    args = validate_args(c.schema, grader.get('args', {}), c.name)
    problem = Problem(splits, lambda item: copy.deepcopy(item.messages if item.messages is not None else item.data['prompt']),
                      lambda item, reply: c.call(item, reply, **args), _baselines(spec.get('prompt_baselines', {})),
                      cases=spec.get('cases'), score=spec.get('score', 'mean'),
                      elicitors_note=spec.get('elicitors_note', 'No prompt baseline supplied in this manifest.'),
                      max_new_tokens=spec.get('max_new_tokens', 64), decoding=spec.get('decoding', {}),
                      chat_template=spec.get('chat_template', {}))
    openings = spec.get('openings', {})
    if not isinstance(openings, dict) or any(not isinstance(k, str) or not k or not isinstance(v, str) for k, v in openings.items()):
        raise ValueError('openings must map nonempty names to reply text')
    problem.openings = copy.deepcopy(openings)
    protected = spec.get('protected_cases', [])
    if not isinstance(protected, list) or any(not isinstance(c, str) or not c for c in protected):
        raise ValueError('protected_cases must be a list of case names')
    problem.protected_cases = tuple(protected)
    problem.data_card, problem.manifest = card, spec
    return problem


def file_component(path):
    """Describe a manifest factory with the same component metadata as Python problems."""
    if not Path(path).is_file():
        raise ValueError(f'no such problem file: {path}')
    try:
        spec = json.loads(Path(path).read_text())
    except ValueError as exc:
        raise ValueError(f'{path}: a problem file is a JSON manifest; {exc}') from exc
    if not isinstance(spec, dict) or not all(isinstance(spec.get(k), str) for k in ('name', 'version')):
        raise ValueError(f'{path}: a problem file is a JSON manifest with name, version, splits, grader and data_card')
    return Component(spec['name'], 'problem', spec['version'], lambda: load_problem(path),
                     dict(type='object', properties={}, required=[], additionalProperties=False))


def scaffold_jsonl(source, target, name='local.data'):
    """Split an existing JSONL by its split column and write a checksummed manifest."""
    source, target = Path(source), Path(target)
    target.mkdir(parents=True, exist_ok=True)
    rows = read_jsonl(source)
    if not rows:
        raise ValueError('source JSONL is empty')
    splits = {'practice': [], 'dev': [], 'confirm': []}
    groups = list(dict.fromkeys(row.get('group', row.get('qgroup', row.get('id'))) for row in rows))
    for row in rows:
        group = row.get('group', row.get('qgroup', row.get('id')))
        split = row.get('split', ('practice', 'dev', 'confirm')[groups.index(group) % 3])
        split = 'confirm' if split == 'dev_confirm' else split
        if split not in splits:
            raise ValueError('unknown split: ' + str(split))
        splits[split].append(dict(row, group=group))
    files = {s: s + '.jsonl' for s in splits}
    if any((target / f).exists() for f in list(files.values()) + ['problem.json']):
        raise ValueError(f'scaffold destination already exists: {target} holds problem.json or split files; '
                         'choose another --dir, or remove those files to write them again')
    hashes = {}
    for split, values in splits.items():
        file = target / files[split]
        file.write_text(''.join(json.dumps(row) + '\n' for row in values))
        hashes[files[split]] = hashlib.sha256(file.read_bytes()).hexdigest()
    spec = dict(name=name, version='1-A', splits=files, field_mapping={}, grader='exact_match',
                prompt_baselines={}, elicitors_note='No baseline supplied; add one before claiming.',
                score='mean', max_new_tokens=64, decoding={}, data_card=dict(
                    source=source.name, licence='unspecified', revision=hashlib.sha256(source.read_bytes()).hexdigest(),
                    counts={s: len(v) for s, v in splits.items()}, sha256=hashes))
    path = target/'problem.json'
    path.write_text(json.dumps(spec, indent=2) + '\n')
    return path


def score_replies(path, problem, seed=0):
    """Score unique external ids and resample whole groups for a 95% mean interval."""
    lookup = {item.id: item for values in problem.items_by_split.values() for item in values}
    rows = read_jsonl(path)
    ids = [row['id'] for row in rows]
    if not rows or len(ids) != len(set(ids)):
        raise ValueError('replies must be nonempty with unique ids')
    if set(ids) - set(lookup):
        raise ValueError('unknown reply ids: ' + str(sorted(set(ids) - set(lookup))))
    items = [lookup[i] for i in ids]
    scores = [problem.grade(item, Reply(row['reply'], row.get('finish_reason', 'eos'))) for item, row in zip(items, rows)]
    if any(type(s) not in (int, float) or not math.isfinite(s) or not 0 <= s <= 1 for s in scores):
        raise ValueError('grader must return finite scores in [0, 1]')
    cases, groups = [i.case for i in items], [i.group for i in items]
    return dict(n=len(rows), mean=mean_score(scores, cases, problem.score),
                interval=paired_interval(scores, [0.]*len(scores), groups, seed, cases=cases, mode=problem.score))


def _insert_before_final(prompt, text):
    """Insert reasoning instructions ahead of the stored final-answer block."""
    messages = copy.deepcopy(messages_of(prompt))
    body = messages[-1]['content']
    marker = '\n\nQuestion: ' if '\n\nQuestion: ' in body else "\n\nGive your final answer in the form 'Answer: <answer>'."
    if marker not in body:
        raise ValueError('reasoning baseline requires a recognized final-answer block')
    head, tail = body.rsplit(marker, 1)
    messages[-1]['content'] = head + '\n\n' + text + marker + tail
    return messages


def _prepend_history(prompt, history):
    """Insert frozen practice examples after an optional system message."""
    messages = copy.deepcopy(messages_of(prompt))
    at = int(messages[0]['role'] == 'system')
    messages[at:at] = copy.deepcopy(history)
    return messages
