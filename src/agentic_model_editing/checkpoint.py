"""Atomic run bindings and completed-arm reuse; next read runner.py."""
import json
import os
from dataclasses import asdict
from pathlib import Path
from .subject import digest
from .records import scrub
from .leaf_store import pack_leaves, unpack_leaves


def atomic_json(path, value):
    """Publish a complete JSON object with an atomic rename."""
    path = Path(path)
    temporary = path.with_suffix(path.suffix + '.tmp')
    with temporary.open('w') as stream:
        json.dump(scrub(value), stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def bind(directory, bindings, force=False):
    """Refuse changed config, data, seed or versions before reusing an arm."""
    bindings = scrub(bindings)
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / 'resume.json'
    if force:
        for old in directory.glob('arm-*.json*'):
            old.unlink()
        for name in ('result.json', 'resume.json'):
            (directory/name).unlink(missing_ok=True)
    if path.exists():
        previous = json.loads(path.read_text())
        for key in ('seed', 'config', 'data_sha256', 'full_data_sha256', 'versions', 'code_version', 'components', 'subject'):
            if previous.get(key) != bindings.get(key):
                from .subject import _changed_state
                changed = _changed_state(previous.get(key), bindings.get(key), key)
                where = next((c for c in changed if c.endswith('.name')), changed[0])
                raise ValueError(f'resume mismatch: {where} differs from the run already in this folder; '
                                 'use a new --out or --force')
    elif (directory/'result.json').exists():
        raise ValueError('resume bindings missing for existing result')
    else:
        atomic_json(path, bindings)


def cached_arm(directory, subject, problem, policy, split, evaluate, arm_index=0, **kwargs):
    """Reuse only a whole completed arm; journal each generated item's reply and grade."""
    from .runner import data_hash
    request = dict(arm_index=arm_index, data=data_hash(problem), policy=policy, split=split,
                   elicitor=kwargs.get('elicitor'), shuffle=kwargs.get('shuffle') is not None)
    request = scrub(request)
    path = Path(directory) / ('arm-' + digest(request) + '.json')
    if path.exists():
        saved = json.loads(path.read_text())
        if saved['request'] != request or digest(saved['result']) != saved['result_sha256']:
            raise ValueError('resume arm checksum mismatch: ' + path.name)
        for receipt in saved['receipts']:
            subject.meter.charge(receipt['purpose'], receipt['batch_size'])
        import sys
        print(f"Reused finished arm: {split}, {len(saved['result']['ids'])} items", file=sys.stderr)
        return unpack_leaves(saved['result'])
    journal = path.with_suffix('.jsonl')
    journal.write_text('')
    items = problem.items_by_split[split]
    def publish(index, reply):
        item = items[index]
        row = dict(id=item.id, reply=asdict(reply), credit=problem.grade(item, reply))
        with journal.open('a') as stream:
            stream.write(json.dumps(scrub(row), allow_nan=False) + '\n')
            stream.flush()
            os.fsync(stream.fileno())
    before = len(subject.meter.receipts)
    result = evaluate(subject, problem, policy, split, on_item=publish, **kwargs)
    result = scrub(result)
    stored = pack_leaves(result)        # each distinct leaf once; the checksum is of what the file holds
    atomic_json(path, dict(request=request, result=stored, result_sha256=digest(stored), receipts=subject.meter.receipts[before:]))
    return result
