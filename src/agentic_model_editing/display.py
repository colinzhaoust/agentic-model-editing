"""Stable human output; exact machine records stay untouched. Next read cli.py."""
import hashlib
import json
import math
import os
from pathlib import Path

ARMS = ('unedited', 'edit', 'placebo', 'best_prompt')


def canonical(value):
    """Round floats to ten significant digits for display hashes, never integrity checks."""
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError('display requires finite floats')
        return float(format(value, '.10g')) if value else 0.0
    if isinstance(value, dict):
        return {k: canonical(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [canonical(v) for v in value]
    return value


def state_digest(value):
    """Hash canonical display state without changing the exact backend fingerprint."""
    return hashlib.sha256(json.dumps(canonical(value), sort_keys=True, allow_nan=False).encode()).hexdigest()


def number(value, vector=False, signed=False):
    """Scores use three decimals; vector entries use four significant digits."""
    value = canonical(float(value))
    text = format(value, '.4g' if vector else '+.3f' if signed else '.3f')
    return text.replace('-', '', 1) if text.startswith('-') and float(text) == 0 else text


def human(value, vectors=False):
    """Render nested values with stable floats and at most four entries per vector."""
    if isinstance(value, float):
        return number(value, vector=vectors)
    if isinstance(value, dict):
        return '{' + ', '.join(json.dumps(k) + ': ' + human(v, vectors or (k in ('vector', 'weights', 'std', 'mean') and isinstance(v, (list, tuple))))
                               for k, v in sorted(value.items())) + '}'
    if isinstance(value, (list, tuple)):
        is_vector = vectors and all(type(v) in (int, float) for v in value)
        entries = [number(v, vector=True) if is_vector else human(v, vectors) for v in (value[:4] if is_vector else value)]
        return '[' + ', '.join(entries + (['…'] if is_vector and len(value) > 4 else [])) + ']'
    return json.dumps(value, ensure_ascii=False)


def policy_summary(policy):
    """Summarize tool calls and route branches on one line, with vector dimensions."""
    def argument(name, value):
        if name == 'columns' and isinstance(value, list):
            return 'indices[' + str(len(value)) + ']'    # which hidden units, often dozens of them
        if isinstance(value, list) and all(type(v) in (int, float) for v in value):
            return 'vector[' + str(len(value)) + ']'
        if isinstance(value, list) and len(value) > 8 and all(isinstance(v, str) for v in value):
            return 'words[' + str(len(value)) + ']'      # a fitted vocabulary would otherwise fill the line
        return human(value)
    if isinstance(policy, list):
        return '; '.join(call['tool'] + '(' + ', '.join(k + '=' + argument(k, v)
                        for k, v in sorted(call.get('args', {}).items())) + ')' for call in policy) or '[]'
    route = policy['route']
    condition = policy_summary([route['score']]) + ' ' + route.get('comparator', 'gt') + ' ' + number(route['threshold'])
    extra = '; missing=' + (policy_summary(route['missing']) if isinstance(route.get('missing'), (list, dict)) else human(route['missing'])) if 'missing' in route else ''
    return 'if ' + condition + ': ' + policy_summary(route['above']) + '; else: ' + policy_summary(route['below']) + extra


def first_sentence(text):
    """The first sentence of a docstring's first line: up to a full stop followed by a space and a capital."""
    import re
    line = (text or '').strip().splitlines()[0] if (text or '').strip() else ''
    match = re.match(r'(.+?[.!?])(?=\s+[A-Z`"(]|$)', line)
    return match.group(1) if match else line


def path_label(path):
    """Show usable paths relative to the working directory without home prefixes."""
    return Path(os.path.relpath(path)).as_posix()


def source_location(component):
    """Format a component's internal source address for public command output."""
    import inspect
    path = Path(inspect.getsourcefile(component.fn))
    try:
        name = path.relative_to(Path(__file__).parent.parent).as_posix()
    except ValueError:
        name = path.name
    return f'{name}:{component.fn.__code__.co_firstlineno}'


def component_metadata(component):
    """Keep internal source addresses available while making CLI metadata portable."""
    return dict(component.describe(), defined_at=source_location(component))
