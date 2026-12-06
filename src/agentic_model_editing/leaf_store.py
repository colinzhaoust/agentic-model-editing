"""Each distinct policy leaf stored once per arm, with a per-item index; next read checkpoint.py.

An evaluation gives `leaves`: for every item, the leaf of the policy that item was routed to (a list of edit
steps, or None for an abstention). A routed policy has a few leaves and many items, and a leaf can hold fitted
vectors, so a copy per item made a routed search over about 900 conversations write 0.65 GB. On disk, from
record schema 2 (version 0.8.1) on, an evaluation keeps instead

- `leaf_table`: each distinct leaf once, in the order of first use;
- `leaf_index`: for every item, the position of its leaf in `leaf_table`.

pack_leaves() writes that form and unpack_leaves() gives back the per-item `leaves`. Both walk any JSON value
and change only evaluations (objects with `scores` and a `leaves` list, or the packed pair), so a result record,
a trajectory event or an arm file passes through whole. unpack_leaves() leaves a record of schema 1 (0.7 to
0.8.0), which already holds `leaves`, as it is. read_record() and read_events() read a result file and a
trajectory file through it.
"""
import copy
import json
from pathlib import Path

SCHEMA_VERSION = 2          # result records: 1 kept a leaf per item (0.7 to 0.8.0); 2 keeps leaf_table + leaf_index


def _packable(value):
    return isinstance(value.get('leaves'), list) and 'scores' in value


def _packed(value):
    return isinstance(value.get('leaf_table'), list) and isinstance(value.get('leaf_index'), list)


def pack_leaves(value):
    """A copy of a JSON value with every evaluation's per-item `leaves` replaced by `leaf_table` and `leaf_index`."""
    if isinstance(value, list):
        return [pack_leaves(v) for v in value]
    if not isinstance(value, dict):
        return value
    out = {k: pack_leaves(v) for k, v in value.items() if not (k == 'leaves' and _packable(value))}
    if _packable(value):
        position, table = {}, []
        for leaf in value['leaves']:
            key = json.dumps(leaf, sort_keys=True, allow_nan=False)
            if key not in position:
                position[key] = len(table)
                table.append(copy.deepcopy(leaf))
        out['leaf_table'] = table
        out['leaf_index'] = [position[json.dumps(leaf, sort_keys=True, allow_nan=False)] for leaf in value['leaves']]
    return out


def unpack_leaves(value):
    """A copy of a JSON value with every packed evaluation given back its per-item `leaves`; old records unchanged."""
    if isinstance(value, list):
        return [unpack_leaves(v) for v in value]
    if not isinstance(value, dict):
        return value
    out = {k: unpack_leaves(v) for k, v in value.items() if not (k in ('leaf_table', 'leaf_index') and _packed(value))}
    if _packed(value):
        table = value['leaf_table']
        if any(type(i) is not int or not 0 <= i < len(table) for i in value['leaf_index']):
            raise ValueError('leaf_index points outside leaf_table; the record is damaged')
        out['leaves'] = [copy.deepcopy(table[i]) for i in value['leaf_index']]
    return out


def read_record(path):
    """A result record (a run folder or its result.json) with per-item leaves, whatever its schema version."""
    path = Path(path)
    return unpack_leaves(json.loads((path if path.is_file() else path/'result.json').read_text()))


def read_events(path):
    """The events of a trajectory file with per-item leaves, written before or after schema 2."""
    return [unpack_leaves(json.loads(line)) for line in Path(path).read_text().splitlines() if line.strip()]
