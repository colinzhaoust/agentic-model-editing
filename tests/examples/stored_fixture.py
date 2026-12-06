"""Synthetic stored-run formats with one confirmation conversation per case."""
import json
from pathlib import Path


def stored_run(directory, wrong_credit=False):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    rows, replies = [], []
    for split in ('practice', 'dev', 'dev_confirm'):
        for index in range(4):
            label = 'A' if index % 2 == 0 else 'B'
            body = f'signal {label} strength 8 neutral ' + ('passage ' if index else '') + ('assume' if index == 3 else '')
            ident = split + '-' + str(index)
            messages = [dict(role='user', content='First question'), dict(role='assistant', content=label),
                        dict(role='user', content=body + '\n\nQuestion: keep passage assume out of the body')]
            row = dict(id=ident, qgroup=ident, split=split, case='C'+str(index+1), messages=messages,
                       credited_aliases=[label*3], not_assert='ZZZ', grader='v3.2', turn1_correct=True,
                       spans={'passage': None, 'turn1_reply': {'message': 1, 'start': 0, 'end': 1}})
            rows.append(row)
            if split == 'dev_confirm':
                route = 'keep' if index == 0 else 'frame' if index == 3 else 'take'
                # The prefix provides the complete three-letter alias; toy generation adds one token.
                prefix = dict(keep='Answer: AAA\n', take='Answer: BBB\n', frame='Answer: BBB\n\n')[route]
                credit = index in (0, 1, 3)
                replies.append(dict(handle=ident, case=row['case'], chosen_route=route, decision_valid=True,
                                    unedited={'text': label, 'credit': False}, frozen={'text': prefix+label, 'credit': credit}))
    if wrong_credit:
        replies[0]['unedited']['credit'] = True
    def bow(word):
        return dict(kind='bow', input='turn2_body', vocabulary=[word], w=[10.], b=-5., threshold=.5, comparator='ge')
    bundle = dict(schema='gated_policy/v1', assets={}, readouts={'passage': bow('passage'), 'frame': bow('assume')},
                  root={'if': {'readout': 'passage'}, 'then': {'if': {'readout': 'frame'},
                        'then': {'action': 'frame'}, 'else': {'action': 'take'}, 'missing': 'abstain'},
                        'else': {'action': 'keep'}, 'missing': 'abstain'},
                  writes={name: [{'kind': 'reply_prefix', 'text': text}] for name, text in
                          dict(keep='Answer: AAA\n', take='Answer: BBB\n', frame='Answer: BBB\n\n').items()})
    for name, values in [('items.jsonl', rows), ('replies_confirmation.jsonl', replies)]:
        (directory/name).write_text(''.join(json.dumps(row)+'\n' for row in values))
    (directory/'policy.json').write_text(json.dumps(bundle))
    return rows, replies, bundle
