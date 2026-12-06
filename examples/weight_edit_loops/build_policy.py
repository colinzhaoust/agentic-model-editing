"""Turn a stored directional weight edit into a fixed policy for `ame run --policy`; next read README.md here.

Standard library only. The input holds one strength and, per layer, a direction and the columns it is
removed from:

    {"strength": 6.0, "layers": {"15": {"vector": [...], "columns": [...]}, "19": {"vector": [...], "columns": [...]}}}

The output is a list of weights.remove_direction calls, one per layer, in ascending layer order.
"""
import argparse
import json
import math
from pathlib import Path

TOOL = 'weights.remove_direction'


def number(value, label):
    """A finite JSON number as a float; booleans and text are refused."""
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f'{label} must be a finite number')
    return float(value)


def build_policy(edit):
    """Validate the stored edit and return the policy: one call per layer, lowest layer first."""
    if not isinstance(edit, dict) or set(edit) != {'strength', 'layers'}:
        raise ValueError('the edit must be an object with exactly the keys strength and layers')
    strength = number(edit['strength'], 'strength')
    layers = edit['layers']
    if not isinstance(layers, dict) or not layers:
        raise ValueError('layers must map at least one layer index to its vector and columns')
    if any(not name.isdigit() for name in layers) or len({int(name) for name in layers}) != len(layers):
        raise ValueError('every key of layers must be a distinct layer index written in digits, for example "15"')
    policy = []
    for name in sorted(layers, key=int):
        entry = layers[name]
        if not isinstance(entry, dict) or 'vector' not in entry or set(entry) - {'vector', 'columns'}:
            raise ValueError(f'layer {name} must be an object with vector and, optionally, columns')
        if not isinstance(entry['vector'], list) or not entry['vector']:
            raise ValueError(f'layer {name}: vector must be a nonempty list of numbers')
        args = dict(vector=[number(x, f'layer {name}: every vector entry') for x in entry['vector']],
                    layer=int(name), strength=strength)
        columns = entry.get('columns')
        if columns is not None:
            if not isinstance(columns, list) or not columns or any(type(c) is not int or c < 0 for c in columns):
                raise ValueError(f'layer {name}: columns must be a nonempty list of whole numbers from 0')
            args['columns'] = sorted(set(columns))
        policy.append(dict(tool=TOOL, args=args))
    return policy


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--edit', required=True, help='JSON file with strength and layers')
    parser.add_argument('--out', required=True, help='where to write the policy, for example policy.json')
    args = parser.parse_args(argv)
    try:
        policy = build_policy(json.loads(Path(args.edit).read_text(encoding='utf-8')))
        Path(args.out).write_text(json.dumps(policy) + '\n')
    except (OSError, ValueError) as exc:
        parser.exit(1, f'error: {exc}\n')
    print(f'{args.out}: {len(policy)} calls of {TOOL}, layers ' + ', '.join(str(call['args']['layer']) for call in policy))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
