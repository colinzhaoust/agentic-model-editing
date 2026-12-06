"""Generate the opening figure's toy evidence. Next read output.json and docs/style.md."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys
import tempfile
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'src'))
from agentic_model_editing import run
from agentic_model_editing.display import number, policy_summary
from agentic_model_editing.registry import get


def documents():
    """Select one repaired confirm item and retain the referee's full-population verdict."""
    config = dict(problem='toy.habit', controller='grid.route', budget=25, seed=0)
    with tempfile.TemporaryDirectory() as directory:
        record = run(config, out=directory)
    problem = get('toy.habit').call(seed=0)
    before, after = record['controls']['unedited'], record['edited']
    index = next(i for i, (a, b) in enumerate(zip(before['scores'], after['scores'])) if a == 0 and b == 1)
    item = next(item for item in problem.items_by_split['confirm'] if item.id == after['ids'][index])
    inputs = dict(config=config, item=asdict(item), prompt=problem.render(item))
    numbers = {name: dict(difference=number(c['difference'], signed=True),
                         interval=[number(v, signed=True) for v in c['interval']])
               for name, c in record['verdict']['comparisons'].items()}
    output = dict(item_id=item.id, unedited=dict(reply=before['replies'][index]['text'], credit=number(before['scores'][index])),
                  edited=dict(reply=after['replies'][index]['text'], credit=number(after['scores'][index])),
                  policy=policy_summary(record['policy']),
                  referee=dict(n_items=record['verdict']['n_items'], n_groups=record['verdict']['n_groups'],
                               scores={k: number(v) for k, v in record['verdict']['means'].items()},
                               comparisons=numbers, claim=record['verdict']['claim']),
                  passes={k: record['passes'][k] for k in ('controller', 'referee')},
                  scope='One illustrative item; referee numbers use all 200 sealed items, not this item alone.',
                  formatting='Scores and intervals are display strings with three decimals; run result.json keeps full precision.')
    return {name: json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False)+'\n'
            for name, value in (('input.json', inputs), ('output.json', output))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    stale = []
    for name, text in documents().items():
        path = Path(__file__).parent/name
        if args.check:
            if not path.exists() or path.read_text() != text:
                stale.append(name)
        else:
            path.write_text(text)
    if stale:
        print('Stale opening example: ' + ', '.join(stale))
    return bool(stale)


if __name__ == '__main__':
    raise SystemExit(main())
