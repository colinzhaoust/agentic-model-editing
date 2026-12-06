"""Group-paired inference and mandatory result validation.

Next read reference.py for the public interface.
"""
import math
import random
import re
from dataclasses import dataclass, field


@dataclass
class Arm:
    """Per-item scores with optional case labels and bootstrap groups."""
    scores: list
    cases: list = field(default_factory=list)
    groups: list = field(default_factory=list)


Verdict = dict


def mean_score(scores, cases=(), mode='mean'):
    """Average item scores or give each case equal weight."""
    if mode not in ('mean', 'mean_over_cases'):
        raise ValueError('score must be mean or mean_over_cases')
    if not scores:
        raise ValueError('cannot score an empty arm')
    if mode == 'mean_over_cases':
        if len(cases) != len(scores) or any(c is None for c in cases):
            raise ValueError('mean_over_cases requires a case for every item')
        by_case = {}
        for score, case in zip(scores, cases):
            by_case.setdefault(case, []).append(score)
        return sum(sum(v)/len(v) for v in by_case.values())/len(by_case)
    return sum(scores)/len(scores)


def paired_interval(a, b, groups, seed=0, samples=1000, cases=(), mode='mean'):
    """Bootstrap whole question groups and return a seeded 95 percent paired interval."""
    if not (len(a) == len(b) == len(groups)) or not a:
        raise ValueError('paired arms and groups must have equal, nonzero lengths')
    diffs = [x-y for x, y in zip(a, b)]
    grouped = {}
    for i, group in enumerate(groups):
        grouped.setdefault(group, []).append(i)
    if all(x == diffs[0] for x in diffs):
        return [diffs[0], diffs[0]]
    rng = random.Random(seed)
    indices = list(grouped.values())
    values = []
    if mode == 'mean':
        totals = [(sum(diffs[i] for i in row), len(row)) for row in indices]
        for _ in range(samples):
            selected = rng.choices(totals, k=len(totals))
            values.append(sum(v[0] for v in selected)/sum(v[1] for v in selected))
    else:
        for _ in range(samples):
            selected = [i for row in rng.choices(indices, k=len(indices)) for i in row]
            values.append(mean_score([diffs[i] for i in selected], [cases[i] for i in selected], mode))
    values.sort()
    return [values[int(.025*(samples-1))], values[int(.975*(samples-1))]]


def compare_arms(arms, groups, seed=0, score='mean', min_groups=30):
    """Compute three paired comparisons and refuse claims below the group floor."""
    needed = {'unedited', 'edit', 'placebo', 'best_prompt'}
    if not needed.issubset(arms):
        raise ValueError('referee needs unedited, edit, placebo and best_prompt arms')
    arms = {name: arms[name] for name in ('unedited', 'edit', 'placebo', 'best_prompt')}
    edit = arms['edit']
    for name, arm in arms.items():
        if len(arm.scores) != len(groups) or any(type(x) not in (int, float) or not math.isfinite(x) or not 0 <= x <= 1 for x in arm.scores):
            raise ValueError(f'{name}: scores must match groups and be finite numbers in [0, 1]')
    means = {name: mean_score(arm.scores, arm.cases, score) for name, arm in arms.items()}
    comparisons = {}
    for name in ('unedited', 'placebo', 'best_prompt'):
        comparisons[name] = dict(difference=means['edit']-means[name],
                                 interval=paired_interval(edit.scores, arms[name].scores, groups, seed, cases=edit.cases, mode=score))
    per_case = {}
    if edit.cases and any(c is not None for c in edit.cases):
        for case in sorted(set(edit.cases)):
            per_case[case] = {name: mean_score([v for v, c in zip(arm.scores, edit.cases) if c == case]) for name, arm in arms.items()}
    reasons = []
    if len(set(groups)) < min_groups:
        reasons.append(f'too few groups: {len(set(groups))} < {min_groups}')
    for name, comparison in comparisons.items():
        if comparison['interval'][0] <= 0:
            reasons.append(f'edit does not beat {name}: lower bound <= 0')
    return dict(means=means, comparisons=comparisons, per_case=per_case, min_groups=min_groups,
                claim_refused=reasons,
                n_items=len(groups), n_groups=len(set(groups)),
                claim=not reasons)


REQUIRED = ('schema_version', 'controls', 'verdict', 'seed', 'passes', 'components', 'subject',
            'fingerprints', 'code_version', 'library_versions', 'utc_time', 'policy', 'budget',
            'data_sha256', 'edited', 'score', 'status', 'config')


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def validate_result(record):
    """Validate provenance, arm alignment, arithmetic and every mandatory control."""
    errors = []
    def need(value, fields, path):
        if not isinstance(value, dict):
            errors.append(f'{path} must be an object')
            value = {}
        for field in fields:
            if field not in value:
                errors.append(f'missing {path + "." if path else ""}{field}')
        return value
    if not isinstance(record, dict):
        return ['result must be a JSON object']
    need(record, REQUIRED, '')
    controls = need(record.get('controls', {}), ('unedited', 'placebo', 'best_prompt'), 'controls')
    verdict = need(record.get('verdict', {}), ('means', 'comparisons', 'n_items', 'n_groups', 'claim', 'claim_refused', 'per_case'), 'verdict')
    means = need(verdict.get('means', {}), ('unedited', 'edit', 'placebo', 'best_prompt'), 'verdict.means')
    comparisons = need(verdict.get('comparisons', {}), ('unedited', 'placebo', 'best_prompt'), 'verdict.comparisons')
    reasons = verdict.get('claim_refused')
    if not isinstance(reasons, list) or any(not isinstance(r, str) or not r for r in reasons):
        errors.append('verdict.claim_refused must be a list of reasons')
        reasons = []
    if type(verdict.get('claim')) is not bool:
        errors.append('verdict.claim must be boolean')
    if verdict.get('claim') is False and not reasons:
        errors.append('a refused claim needs claim_refused reasons')
    if verdict.get('claim') is True and reasons:
        errors.append('a claim cannot have claim_refused reasons')
    mode = record.get('score', 'mean')
    if mode not in ('mean', 'mean_over_cases'):
        errors.append('score must be mean or mean_over_cases')
        mode = 'mean'
    arms = dict(controls, edit=record.get('edited', {}))
    computed, alignment = _check_arm_scores(arms, verdict, means, comparisons, reasons, mode, errors, need)
    _check_comparisons(arms, comparisons, computed, verdict, errors, need)
    _check_case_means(arms, computed, alignment, verdict, errors)
    for key in ('n_items', 'n_groups'):
        if type(verdict.get(key)) is not int or verdict[key] < 1:
            errors.append(f'verdict.{key} must be a positive integer')
    floor = verdict.get('min_groups', 30)
    if type(floor) is not int or floor < 1:
        errors.append('min_groups must be a positive integer')
    elif type(verdict.get('n_groups')) is int and verdict['n_groups'] < floor:
        reason = f"too few groups: {verdict['n_groups']} < {floor}"
        if verdict.get('claim') or reason not in reasons:
            errors.append(reason + '; claim must be refused with this reason')
    if record.get('trial') and verdict.get('claim'):
        errors.append('trial runs cannot claim')
    _check_accounting(record, errors, need)
    _check_provenance(record, verdict, reasons, errors, need)
    return errors


def _check_arm_scores(arms, verdict, means, comparisons, reasons, mode, errors, need):
    computed = {}
    alignment = None
    for name in ('unedited', 'edit', 'placebo', 'best_prompt'):
        arm = arms.get(name, {})
        path = 'edited' if name == 'edit' else 'controls.' + name
        if isinstance(arm, dict) and 'reason' in arm:
            if name not in ('placebo', 'best_prompt'):
                errors.append(f'{path}: reason is allowed only for absent placebo or best_prompt')
                continue
            if any(key in arm for key in ('scores', 'mean', 'ids', 'groups')):
                errors.append(f'{path}: an absent control cannot also contain scores or a mean')
            reason = arm['reason']
            if not isinstance(reason, str) or not reason:
                errors.append(f'{path}.reason must be nonempty text')
            if verdict.get('claim') is not False:
                errors.append(f'claim must be false when no {name} exists')
            if reason not in reasons:
                errors.append(f'{path}.reason must appear in claim_refused')
            if means.get(name) is not None:
                errors.append(f'verdict.means.{name} must be null for absent control')
            if not isinstance(comparisons.get(name), dict) or comparisons[name].get('reason') != reason:
                errors.append(f'verdict.comparisons.{name} must give the absence reason')
            continue
        arm = need(arm, ('scores', 'mean', 'ids', 'groups', 'cases', 'replies'), path)
        scores = arm.get('scores')
        if not isinstance(scores, list) or not scores or any(not _number(x) or not 0 <= x <= 1 for x in scores):
            errors.append(f'{path}.scores must contain finite numbers in [0, 1]')
            continue
        valid = True
        for key in ('ids', 'groups', 'cases', 'replies') + (('leaf_index',) if 'leaf_index' in arm else ()):
            if not isinstance(arm.get(key), list) or len(arm[key]) != len(scores):
                errors.append(f'{path}.{key} must match scores length')
                valid = False
        if not valid:
            continue
        if any(not isinstance(i, (str, int)) for i in arm['ids'] + arm['groups']):
            errors.append(f'{path}.ids and groups must be strings or integers')
            continue
        if any(c is not None and not isinstance(c, str) for c in arm['cases']):
            errors.append(f'{path}.cases must be strings or null')
            continue
        if len(set(arm['ids'])) != len(scores):
            errors.append(f'{path}.ids must be unique')
        if alignment is None:
            alignment = (arm['ids'], arm['groups'], arm['cases'])
        elif alignment != (arm['ids'], arm['groups'], arm['cases']):
            errors.append(f'{path}: item ids, groups and cases disagree with unedited')
        if len(scores) != verdict.get('n_items') or len(set(arm['groups'])) != verdict.get('n_groups'):
            errors.append(f'{path}: n_items or n_groups disagrees with stored items')
        try:
            computed[name] = mean_score(scores, arm['cases'], mode)
        except ValueError as exc:
            errors.append(f'{path}: {exc}')
            continue
        for label, value in ((path+'.mean', arm.get('mean')), ('verdict.means.'+name, means.get(name))):
            if not _number(value) or not math.isclose(value, computed[name], abs_tol=1e-12):
                errors.append(f'{label} disagrees with scores: expected {computed[name]}, got {value}')
    return computed, alignment


def _check_comparisons(arms, comparisons, computed, verdict, errors, need):
    for name in ('unedited', 'placebo', 'best_prompt'):
        arm = arms.get(name, {})
        if name in ('placebo', 'best_prompt') and isinstance(arm, dict) and 'reason' in arm:
            continue
        comparison = need(comparisons.get(name, {}), ('difference', 'interval'), 'verdict.comparisons.'+name)
        difference, interval = comparison.get('difference'), comparison.get('interval')
        if not _number(difference):
            errors.append(f'verdict.comparisons.{name}.difference must be a finite number')
        elif name in computed and 'edit' in computed and not math.isclose(difference, computed['edit']-computed[name], abs_tol=1e-12):
            errors.append(f'verdict.comparisons.{name}.difference disagrees with paired scores')
        if not isinstance(interval, list) or len(interval) != 2 or not all(_number(v) for v in interval) or interval[0] > interval[1]:
            errors.append(f'verdict.comparisons.{name}.interval must be two ordered finite numbers')
        elif _number(difference) and not interval[0]-1e-12 <= difference <= interval[1]+1e-12:
            errors.append(f'verdict.comparisons.{name}.interval must contain its difference')
        if verdict.get('claim') and (not isinstance(interval, list) or len(interval) != 2 or not _number(interval[0]) or interval[0] <= 0):
            errors.append('claim requires three strictly positive lower bounds')


def _check_case_means(arms, computed, alignment, verdict, errors):
    per_case = verdict.get('per_case', {})
    if not isinstance(per_case, dict):
        errors.append('verdict.per_case must be an object')
    elif alignment is not None and all(c is not None for c in alignment[2]):
        expected_cases = set(alignment[2])
        if set(per_case) != expected_cases:
            errors.append('verdict.per_case must cover every case')
        for case in expected_cases:
            row = per_case.get(case, {})
            if not isinstance(row, dict):
                errors.append(f'verdict.per_case.{case} must be an object')
                continue
            for name in computed:
                values = [score for score, label in zip(arms[name]['scores'], arms[name]['cases']) if label == case]
                expected = sum(values)/len(values)
                if not _number(row.get(name)) or not math.isclose(row[name], expected, abs_tol=1e-12):
                    errors.append(f'verdict.per_case.{case}.{name} disagrees with scores')


def _check_accounting(record, errors, need):
    passes = need(record.get('passes', {}), ('controller', 'referee', 'controller_receipts', 'referee_receipts'), 'passes')
    for key in ('controller', 'referee'):
        count = passes.get(key)
        if type(count) is not int or count < 0:
            errors.append(f'passes.{key} must be a nonnegative integer')
        if not isinstance(passes.get(key+'_receipts'), list) or len(passes[key+'_receipts']) != count:
            errors.append(f'passes.{key}_receipts must match the pass count')
    budget = record.get('budget')
    if budget is not None and (type(budget) is not int or budget < 0):
        errors.append('budget must be a nonnegative integer or null')
    elif budget is not None and type(passes.get('controller')) is int and passes['controller'] > budget:
        errors.append('controller passes exceed budget')


def _check_provenance(record, verdict, reasons, errors, need):
    components = need(record.get('components', {}), ('problem', 'controller', 'referee', 'tools'), 'components')
    for key in ('problem', 'controller', 'referee'):
        entry = need(components.get(key, {}), ('name', 'version', 'args'), 'components.'+key)
        if not isinstance(entry.get('version'), str) or not re.fullmatch(r'[1-9][0-9]*-[A-Za-z0-9]+', entry['version']):
            errors.append(f'components.{key}.version must use N-X')
        if not isinstance(entry.get('args'), dict):
            errors.append(f'components.{key}.args must be an object')
    need(record.get('subject', {}), ('backend', 'name', 'revision', 'config'), 'subject')
    fingerprints = need(record.get('fingerprints', {}), ('before', 'after'), 'fingerprints')
    if fingerprints.get('before') != fingerprints.get('after'):
        errors.append('fingerprints.before and after must agree; model state was not restored')
    for key in ('data_sha256', 'code_version', 'utc_time'):
        if not isinstance(record.get(key), str) or not record[key]:
            errors.append(f'{key} must be nonempty text')
    for key in ('config', 'library_versions'):
        if not isinstance(record.get(key), dict):
            errors.append(f'{key} must be an object')
    if type(record.get('seed')) is not int:
        errors.append('seed must be an integer')
    if record.get('status') not in ('confirmed', 'not_confirmed'):
        errors.append('status must be confirmed or not_confirmed')
    if record.get('status') == 'not_confirmed' and (verdict.get('claim') or 'controller did not confirm' not in reasons):
        errors.append('not_confirmed must refuse claim: controller did not confirm')
    if record.get('schema_version', 1) not in (1, 2):    # 2 stores each distinct leaf once (leaf_store.py)
        errors.append('unsupported schema_version; expected 1 or 2')
    try:
        import json
        json.dumps(record, allow_nan=False)
    except (ValueError, TypeError):
        errors.append('result must contain only finite JSON values')
