"""Regrade stored replies without loading a model; next run replay.py."""
import argparse
import json
from agentic_model_editing.display import human
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from reference_grader import diagnostics
from agentic_model_editing.graders.assertions import explain
from agentic_model_editing.graders import aliases_of
from agentic_model_editing.records import scrub, model_identity
from agentic_model_editing import Item, Reply
from agentic_model_editing.manifest import read_jsonl
from agentic_model_editing.registry import get


def parity(items_path, replies_path, model_name=None, model_revision=None):
    items = {row['id']: Item(row['id'], row['qgroup'], row, case=row['case'], messages=row['messages'])
             for row in read_jsonl(items_path)}
    grader = get('answer_line_alias', 'grader')
    results = model_identity('unknown', model_name, model_revision)
    rows = read_jsonl(replies_path)
    if not rows:
        raise ValueError('empty stored replies')
    for arm in ('unedited', 'frozen'):
        differences = []
        stored_matches = reference_matches = 0
        for row in rows:
            stored = row[arm]
            score = grader.call(items[row['handle']], Reply(stored['text'], stored.get('finish', 'eos')))
            item = items[row['handle']]
            reference = diagnostics(item, stored['text'], stored.get('finish', 'eos'))
            stored_matches += score == float(stored['credit'])
            reference_matches += score == reference['credit']
            if score != float(stored['credit']) or score != reference['credit']:
                differences.append(dict(id=row['handle'], actual=score, stored=stored['credit'],
                    port=explain(stored['text'], aliases_of(item, 'credited_aliases'),
                                 aliases_of(item, 'not_assert') if item.data.get('not_assert') else [],
                                 stored.get('finish', 'eos')),
                    reference=reference))
        results[arm] = dict(n=len(rows), identical_credit=stored_matches,
                            agreement=stored_matches/len(rows), identical_reference_credit=reference_matches,
                            reference_agreement=reference_matches/len(rows), differences=differences)
    return scrub(results)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--replies', required=True)
    parser.add_argument('--items', required=True)
    parser.add_argument('--model-name', help='public name of the model that produced the stored replies')
    parser.add_argument('--model-revision', help='known stored snapshot hash; omit if unavailable')
    parser.add_argument('--json', action='store_true', help='print full-precision machine JSON')
    args = parser.parse_args(argv)
    result = parity(args.items, args.replies, args.model_name, args.model_revision)
    print(json.dumps(result, indent=2, sort_keys=True) if args.json else human(result))
    return int(any(result[arm]['agreement'] != 1 or result[arm]['reference_agreement'] != 1
                   for arm in ('unedited', 'frozen')))


if __name__ == '__main__':
    raise SystemExit(main())
