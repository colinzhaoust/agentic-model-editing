"""Translate stored opening policies without importing research code; next read policy.py."""
import hashlib
import json
import math
from pathlib import Path
from ..policy import load_policy, validate_policy, validate_call, COMPARATORS


def _keys(value, allowed, field, required=()):
    if not isinstance(value, dict):
        raise ValueError(field + ': expected object')
    unknown = set(value) - set(allowed)
    absent = set(required) - set(value)
    if unknown or absent:
        raise ValueError(field + ': unsupported or missing fields ' + str(sorted(unknown | absent)))


def _readout(spec, name):
    field = 'readouts.' + name
    _keys(spec, ('kind', 'input', 'b', 'w', 'mu', 'sd', 'layer', 'vocabulary', 'threshold', 'comparator', 'provenance'),
          field, ('kind', 'input', 'b', 'w', 'threshold', 'comparator'))
    common = dict(weights=spec['w'], bias=spec['b'])
    if spec['kind'] == 'bow':
        if spec['input'] != 'turn2_body':
            raise ValueError(field + '.input: expected turn2_body')
        _keys(spec, ('kind', 'input', 'b', 'w', 'vocabulary', 'threshold', 'comparator', 'provenance'), field, ('vocabulary',))
        return dict(tool='text.bow_score', args=dict(common, vocabulary=spec['vocabulary'], field='turn2_body'))
    if spec['kind'] == 'probe':
        if spec['input'] != 'last_prompt_residual':
            raise ValueError(field + '.input: expected last_prompt_residual')
        _keys(spec, ('kind', 'input', 'b', 'w', 'mu', 'sd', 'layer', 'threshold', 'comparator', 'provenance'), field, ('mu', 'sd', 'layer'))
        return dict(tool='probe.linear_score', args=dict(common, mean=spec['mu'], std=spec['sd'], layer=spec['layer']))
    raise ValueError(field + '.kind: unsupported ' + str(spec['kind']))


def _writes(bundle):
    result = {}
    for name, actions in bundle['writes'].items():
        steps = []
        for action in actions:
            _keys(action, ('kind', 'text'), 'writes.' + name, ('kind', 'text'))
            tool = {'reply_prefix': 'reply.prefix', 'system_prompt': 'prompt.system'}.get(action['kind'])
            if tool is None:
                raise ValueError('writes.' + name + '.kind: unsupported ' + str(action['kind']))
            steps.append(dict(tool=tool, args={'text': action['text']}))
        if len({step['tool'] for step in steps}) != len(steps):
            raise ValueError('writes.' + name + ': repeated text actions are unsupported')
        result[name] = steps
    return result


def convert(bundle):
    """Return a detached policy. Metadata is retained in the import receipt."""
    _keys(bundle, ('schema', 'assets', 'fingerprint', 'model_sha', 'protocol_sha', 'provenance', 'readouts', 'root', 'writes'),
          'policy', ('schema', 'readouts', 'root', 'writes'))
    if bundle['schema'] != 'gated_policy/v1':
        raise ValueError('schema: expected gated_policy/v1')
    if bundle.get('assets'):
        raise ValueError('assets: resolve authenticated assets before importing')
    calls = {name: _readout(spec, name) for name, spec in bundle['readouts'].items()}
    for name, call in calls.items():
        validate_call(call, 'read', None)
        spec = bundle['readouts'][name]
        if spec['comparator'] not in COMPARATORS:
            raise ValueError('readouts.' + name + '.comparator: unsupported')
        if type(spec['threshold']) not in (int, float) or not math.isfinite(spec['threshold']):
            raise ValueError('readouts.' + name + '.threshold: expected finite number')
    writes = _writes(bundle)
    def leaf(name):
        if name == 'abstain':
            return 'abstain'
        if name not in writes:
            raise ValueError('root.action: unknown write ' + str(name))
        return writes[name]
    def walk(node):
        if 'action' in node:
            _keys(node, ('action',), 'root')
            value = leaf(node['action'])
            if value == 'abstain':
                raise ValueError('root.action: abstain supported only as a missing branch')
            return value
        _keys(node, ('if', 'then', 'else', 'missing'), 'root', ('if', 'then', 'else'))
        condition = node['if']
        _keys(condition, ('readout', 'threshold', 'comparator'), 'root.if', ('readout',))
        name = condition['readout']
        if name not in calls:
            raise ValueError('root.if.readout: unknown ' + str(name))
        spec = bundle['readouts'][name]
        return {'route': dict(score=calls[name], threshold=condition.get('threshold', spec['threshold']),
                              comparator=condition.get('comparator', spec['comparator']),
                              above=walk(node['then']), below=walk(node['else']), missing=leaf(node.get('missing', 'abstain')))}
    return validate_policy(walk(bundle['root']))


def load(path, out=None):
    """Import to policy.json plus named array side files; return the resolved policy.

    Relative $file references are read by load_policy. Unknown operations fail with
    their field name. Original metadata and hashes are saved in import.json.
    """
    path = Path(path)
    bundle = load_policy(path)
    policy = convert(bundle)
    directory = Path(out) if out else path.parent / (path.stem + '_imported')
    directory.mkdir(parents=True, exist_ok=True)
    calls = {json.dumps(_readout(spec, name), sort_keys=True): name for name, spec in bundle['readouts'].items()}
    def externalize(node):
        if isinstance(node, list):
            return node
        route = dict(node['route'])
        call = route['score']
        name = calls[json.dumps(call, sort_keys=True)]
        filename = 'readout_' + hashlib.sha256(name.encode()).hexdigest()[:12] + '.json'
        (directory / filename).write_text(json.dumps(call['args'], indent=2) + '\n')
        route['score'] = dict(tool=call['tool'], args={'$file': filename})
        for key in ('above', 'below', 'missing'):
            if isinstance(route[key], (list, dict)):
                route[key] = externalize(route[key])
        return {'route': route}
    (directory/'policy.json').write_text(json.dumps(externalize(policy), indent=2) + '\n')
    receipt = {k: v for k, v in bundle.items() if k not in ('readouts', 'root', 'writes')}
    receipt['source_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
    from ..checkpoint import atomic_json
    atomic_json(directory/'import.json', receipt)
    return policy
