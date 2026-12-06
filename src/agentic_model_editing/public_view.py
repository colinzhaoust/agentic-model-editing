"""Separate public selection feedback from sealed item labels; next read session.py."""
import copy
from dataclasses import replace


def hide_dev_labels(item):
    """Keep observable input fields, withholding case and derived grading metadata."""
    hidden = {'case', 'gold', 'credited_aliases', 'not_assert', 'turn1_correct', 'provenance',
              'trigger', 'passage', 'frame', 'keep', 'contrast_positive', 'contrast_negative'}
    return replace(item, case=None, gold=None, data={k:v for k,v in item.data.items() if k not in hidden})


def public_evaluation(result, split):
    """Publish per-case aggregates without linking dev case labels to item ids."""
    result = copy.deepcopy(result)
    cases = result.get('cases', [])
    result['per_case'] = {case: sum(v for v,c in zip(result['scores'],cases) if c==case)/cases.count(case)
                          for case in sorted({c for c in cases if c is not None})}
    if split == 'dev':
        result.pop('cases', None)
    return result


def resolve_openings(policy, openings):
    """Resolve named prefixes once, before policy validation and commitment."""
    if isinstance(policy, list):
        result = copy.deepcopy(policy)
        for call in result:
            args = call.get('args', {})
            if call.get('tool') == 'reply.prefix' and 'opening' in args:
                name = args.pop('opening')
                if name == '':
                    continue
                if 'text' in args or not isinstance(name,str) or name not in openings:
                    raise ValueError('reply.prefix needs a known opening or literal text, not both')
                args['text'] = openings[name]
        return result
    if isinstance(policy, dict) and isinstance(policy.get('route'), dict):
        result = copy.deepcopy(policy)
        for branch in ('above','below','missing'):
            if isinstance(result['route'].get(branch),(list,dict)):
                result['route'][branch] = resolve_openings(result['route'][branch],openings)
        return result
    return policy


def public_confirmation(value):
    """Detach sealed per-item case labels from controller-visible nested results."""
    if isinstance(value,dict):
        if 'scores' in value and 'cases' in value:
            value = public_evaluation(value,'dev')
        return {k:public_confirmation(v) for k,v in value.items()}
    if isinstance(value,list):
        return [public_confirmation(v) for v in value]
    return copy.deepcopy(value)
