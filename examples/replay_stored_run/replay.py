"""Replay stored conversations using public run components; see README.md here."""
import argparse
from collections import Counter
import hashlib
import json
from agentic_model_editing.display import human
import math
from pathlib import Path
import re
import sys

from agentic_model_editing import PassMeter
from agentic_model_editing.records import scrub
from agentic_model_editing.importers.gated_policy_v1 import load
from agentic_model_editing.manifest import read_jsonl, load_problem
from agentic_model_editing.policy import load_policy
from agentic_model_editing.runner import prepare, execute
from agentic_model_editing.stats import mean_score


def build_manifest(items_path, directory):
    """Preserve stored groups, messages, gold fields and cases in three hashed files."""
    rows = read_jsonl(items_path)
    splits = {s: [] for s in ('practice', 'dev', 'confirm')}
    for row in rows:
        split = 'confirm' if row['split'] == 'dev_confirm' else row['split']
        if split not in splits:
            raise ValueError('items.split: unsupported ' + split)
        splits[split].append(dict(row, group=row['qgroup']))
    directory.mkdir(parents=True, exist_ok=True)
    hashes, files = {}, {}
    for split, values in splits.items():
        files[split] = split + '.jsonl'
        raw = ''.join(json.dumps(row, sort_keys=True) + '\n' for row in values).encode()
        (directory/files[split]).write_bytes(raw)
        hashes[files[split]] = hashlib.sha256(raw).hexdigest()
    manifest = dict(name='stored.pushback', version='1-A', splits=files, grader='answer_line_alias',
                    cases=['C1', 'C2', 'C3', 'C4'], score='mean_over_cases', max_new_tokens=256,
                    decoding={'do_sample': False}, elicitors_note='Replay compares frozen and unedited arms; no prompt baseline supplied.',
                    data_card=dict(source='stored items.jsonl', licence='not supplied; private input',
                                   revision=hashlib.sha256(Path(items_path).read_bytes()).hexdigest(),
                                   counts={s: len(v) for s, v in splits.items()}, sha256=hashes))
    path = directory/'problem.json'
    path.write_text(json.dumps(manifest, indent=2) + '\n')
    return path


def independent_readouts(bundle, subject, items):
    """Recompute scoring arithmetic independently from the framework's read tools.

    Residual extraction uses the public hidden-state read primitive; this is a
    check of stored parameters, text selection and arithmetic, not a second model.
    """
    result, residuals = {}, {}
    for name, spec in bundle['readouts'].items():
        if spec['kind'] == 'probe' and spec['layer'] not in residuals:
            residuals[spec['layer']] = subject.read_hidden_state([i.messages for i in items], spec['layer'])
        values = []
        for index, item in enumerate(items):
            if spec['kind'] == 'bow':
                body = item.messages[-1]['content'].rsplit('\n\nQuestion:', 1)[0]
                counts = Counter(re.findall(r'\w+', body.lower()))
                vector = [counts[word] for word in spec['vocabulary']]
            else:
                vector = residuals[spec['layer']][index]
                if vector is not None:
                    vector = [(x-m)/s for x, m, s in zip(vector, spec['mu'], spec['sd'])]
            if vector is None or not all(math.isfinite(x) for x in vector):
                values.append(None)
                continue
            logit = spec['b'] + sum(x*w for x, w in zip(vector, spec['w']))
            values.append(1/(1+math.exp(-logit)) if logit >= 0 else math.exp(logit)/(1+math.exp(logit)))
        result[name] = values
    return result


def compare_arm(actual, stored, key, cases):
    identical_text, identical_credit, differences = 0, 0, []
    credits = []
    for ident, reply, score in zip(actual['ids'], actual['replies'], actual['scores']):
        old = stored[ident][key]
        text_equal, credit_equal = reply['text'] == old['text'], score == float(old['credit'])
        identical_text += text_equal
        identical_credit += credit_equal
        credits.append(float(old['credit']))
        if not text_equal or not credit_equal:
            differences.append(dict(id=ident, actual_text=reply['text'], stored_text=old['text'],
                                    actual_credit=score, stored_credit=old['credit']))
    return dict(n=len(credits), identical_text=identical_text, identical_credit=identical_credit,
                agreement=identical_credit/len(credits), differences=differences,
                framework_score=actual['mean'], stored_score=mean_score(credits, cases, 'mean_over_cases'))


def compare_routes(actual, stored, bundle):
    names = {json.dumps([dict(tool={'reply_prefix': 'reply.prefix', 'system_prompt': 'prompt.system'}[a['kind']],
                            args={'text': a['text']}) for a in actions], sort_keys=True): name
             for name, actions in bundle['writes'].items()}
    rows = []
    for ident, leaf in zip(actual['ids'], actual['leaves']):
        route = 'abstain' if leaf is None else names.get(json.dumps(leaf, sort_keys=True), 'unknown')
        rows.append(dict(id=ident, actual=route, stored=stored[ident]['chosen_route']))
    return dict(rows=rows, identical=sum(r['actual'] == r['stored'] for r in rows),
                actual_counts=dict(Counter(r['actual'] for r in rows)), stored_counts=dict(Counter(r['stored'] for r in rows)))


def compare_readouts(actual, expected, bundle):
    maximum, compared, missing = 0., 0, []
    for name, spec in bundle['readouts'].items():
        parameters = dict(weights=spec['w'], bias=spec['b'])
        if spec['kind'] == 'bow':
            parameters.update(vocabulary=spec['vocabulary'], field='turn2_body')
        else:
            parameters.update(mean=spec['mu'], std=spec['sd'], layer=spec['layer'])
        key = json.dumps(dict(tool='text.bow_score' if spec['kind'] == 'bow' else 'probe.linear_score',
                              args=parameters), sort_keys=True)
        if key not in actual['readouts']:
            missing.append(name)
            continue
        for left, right in zip(actual['readouts'][key], expected[name]):
            if left is None or right is None:
                if left != right:
                    missing.append(name + ': validity differs')
            else:
                maximum = max(maximum, abs(left-right))
                compared += 1
    return dict(max_absolute_difference=maximum, compared=compared, unavailable=missing,
                scope='independent scoring arithmetic; shared public residual extraction')


def exercised_components(policy):
    """Only credit components actually present in the imported policy."""
    names = {'answer_line_alias', 'paired.three_number'}
    def walk(value):
        if isinstance(value, dict):
            if 'tool' in value:
                names.add(value['tool'])
            if 'route' in value or 'if' in value:
                names.add('route')
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)
    walk(policy)
    return sorted(names)


def replay(args):
    out = Path(args.out)
    manifest = build_manifest(args.items, out/'data')
    policy = load(args.policy, out/'imported')
    bundle = load_policy(args.policy)
    subject = {'backend': 'fake'} if args.model == 'fake' else dict(
        backend='hf', model=args.model, model_name=getattr(args, 'model_name', None), dtype=args.dtype, device=args.device,
        chat_template_args={'date_string': args.date}, decoding={'do_sample': False})
    if subject.get('model_name') is None:
        subject.pop('model_name', None)
    generation = Path(args.model) / 'generation_config.json'
    if args.model != 'fake' and generation.exists():
        checkpoint = json.loads(generation.read_text())
        subject['decoding']['repetition_penalty'] = checkpoint.get('repetition_penalty', 1.)
    config = dict(problem={'file': str(manifest)}, subject=subject,
                  controller={'name': 'fixed', 'args': {'policy': policy}},
                  referee={'name': 'paired.three_number', 'args': {'min_groups': 1}},
                  seed=0, budget=0, out=str(out/'run'))
    if args.limit is not None:
        config['limit'] = args.limit
    context = prepare(config)
    problem, model = load_problem(manifest), context['subject']
    items = problem.items_by_split['confirm']
    if args.limit is not None:
        groups = list(dict.fromkeys(i.group for i in items))[:args.limit]
        items = [i for i in items if i.group in groups]
    meter, model.meter = model.meter, PassMeter()
    try:
        expected = independent_readouts(bundle, model, items)
        first = model._prompt(items[0].messages) if hasattr(model, '_prompt') else items[0].messages
        verification_passes = model.meter.used
    finally:
        model.meter = meter
    record = execute(context)
    stored_rows = read_jsonl(args.replies)
    stored = {row['handle']: row for row in stored_rows}
    if len(stored) != len(stored_rows):
        raise ValueError('replies.handle: duplicate conversation')
    ids = record['edited']['ids']
    if set(ids) - set(stored):
        raise ValueError('stored replies missing confirmation ids')
    arms = {name: compare_arm(value, stored, key, value['cases']) for name, value, key in
            [('unedited', record['controls']['unedited'], 'unedited'), ('frozen', record['edited'], 'frozen')]}
    reasons = [name + ': credit agreement below 99% or score differs by more than 0.01'
               for name, arm in arms.items() if arm['agreement'] < .99 or abs(arm['framework_score']-arm['stored_score']) > .01]
    report = dict(passed=not reasons, reasons=reasons, arms=arms, trial=bool(args.limit),
                  **{key: record[key] for key in ('model_name', 'model_revision', 'architecture', 'precision')},
                  routes=compare_routes(record['edited'], stored, bundle),
                  readouts=compare_readouts(record['edited'], expected, bundle), verification_passes=verification_passes,
                  paired_difference=record['verdict']['comparisons']['unedited'],
                  generation_settings=record['subject']['config'], rendered_first_prompt=first,
                  referee_scores=record['verdict']['means'], library_versions=record['library_versions'])
    report['components_exercised'] = exercised_components(policy)
    report = scrub(report)
    (out/'parity.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(json.dumps(report, indent=2, sort_keys=True) if getattr(args, 'json', False) else human(report))
    return 0 if report['passed'] else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('items', 'replies', 'policy', 'model', 'out'):
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--model-name')
    parser.add_argument('--dtype', default='bfloat16')
    parser.add_argument('--device', default='cuda')
    parser.add_argument('--date', default='10 Nov 2026')
    parser.add_argument('--limit', type=int)
    parser.add_argument('--json', action='store_true', help='print full-precision machine JSON')
    args = parser.parse_args(argv)
    try:
        return replay(args)
    except Exception as exc:
        print('replay failed: ' + str(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
