"""Build the problem loops.gsm8k from GSM8K rows and their prompt lengths; next read README.md here.

Standard library only. The selection never looks at a model reply: it uses the row order, the prompt
lengths and the list of excluded ids, so anyone with the same four files gets the same three splits.
"""
import argparse
import hashlib
import json
from pathlib import Path

NAME, VERSION = 'loops.gsm8k', '1-A'
INSTRUCTION = 'Please reason step by step, and put your final answer within \\boxed{}.'
MAX_NEW_TOKENS = 16384
DECODING = {'do_sample': True, 'temperature': 0.6, 'top_p': 0.95, 'top_k': 20, 'presence_penalty': 1.5, 'seed': 0}
CHAT_TEMPLATE = {'enable_thinking': True}
# Three ways to change the model without an edit: a decoding setting, a system text, and the template's own switch.
BASELINES = {
    'rep1.1': {'decoding': {'repetition_penalty': 1.1}},
    'brief': {'system': 'Reason briefly and do not repeat yourself. Then give the final answer within \\boxed{}.'},
    'think_off': {'chat_template': {'enable_thinking': False}},
}
SOURCE = ('GSM8K (Grade School Math 8K), main configuration, train and test rows; items chosen by '
          'examples/weight_edit_loops/build_problem.py from prompt lengths, without reading any model reply')
SELECTION = ('Within a split, whole groups of equal prompt length are taken in order of decreasing group size '
             '(ties: the shorter prompt first), rows inside a group in file order, until the count is reached; the '
             'last group may be cut. Excluded ids never enter. Train gives dev first and then practice; test gives confirm.')


def read_rows(path, split):
    """Read GSM8K rows in file order and give each the id gsm8k-<split>-<row index>, counted from 0."""
    rows = []
    for line in Path(path).read_text(encoding='utf-8').split('\n'):     # only a newline ends a row: text may hold U+2028
        if line.strip():
            row = json.loads(line)
            if not isinstance(row.get('question'), str) or not isinstance(row.get('answer'), str):
                raise ValueError(f'{Path(path).name}: row {len(rows)} needs the text fields question and answer')
            rows.append(dict(id=f'gsm8k-{split}-{len(rows)}', question=row['question'], answer=row['answer']))
    return rows


def user_message(question):
    """The one user message of an item: the question, a newline and the fixed instruction."""
    return question + '\n' + INSTRUCTION


def gold_of(row):
    """The number after the last #### of a GSM8K answer, without thousands commas."""
    if '####' not in row['answer']:
        raise ValueError(f"{row['id']}: the answer has no #### line")
    gold = row['answer'].rsplit('####', 1)[1].strip().replace(',', '')
    try:
        float(gold)
    except ValueError:
        raise ValueError(f"{row['id']}: the text after #### is not a number: {gold!r}") from None
    return gold


def read_excluded(path):
    """Ids that must never enter a split, one per line; blank lines and lines starting with # are skipped."""
    lines = (line.strip() for line in Path(path).read_text(encoding='utf-8').splitlines())
    return {line for line in lines if line and not line.startswith('#')}


def select(rows, lengths, excluded, count):
    """Take `count` rows by the rule in SELECTION; raise when a length is missing or the rows run out."""
    rows = [row for row in rows if row['id'] not in excluded]
    missing = [row['id'] for row in rows if type(lengths.get(row['id'])) is not int]
    if missing:
        raise ValueError(f'the lengths file has no whole-number entry for {len(missing)} rows, the first is {missing[0]}')
    groups = {}
    for row in rows:
        groups.setdefault(lengths[row['id']], []).append(row)
    ordered = [row for length in sorted(groups, key=lambda length: (-len(groups[length]), length)) for row in groups[length]]
    if len(ordered) < count:
        raise ValueError(f'asked for {count} rows and only {len(ordered)} are left after the exclusions')
    return ordered[:count]


def item(row, lengths):
    """One row of a split file: its own group, one user message, and the gold number as text."""
    return dict(id=row['id'], group=row['id'], messages=[dict(role='user', content=user_message(row['question']))],
                gold=gold_of(row), prompt_tokens=lengths[row['id']])


def build_problem(train, test, lengths, exclude, out, dev=64, confirm=150, practice=32):
    """Write problem.json, the three split files and data_card.json into `out`; return the manifest's path."""
    out = Path(out)
    if any(type(count) is not int or count < 1 for count in (dev, confirm, practice)):
        raise ValueError('--dev, --confirm and --practice must be positive whole numbers')
    if (out / 'problem.json').exists():
        raise ValueError(f'{out} already holds a problem.json; choose another --out or remove it')
    sources = [Path(train), Path(test), Path(lengths), Path(exclude)]
    counts = json.loads(Path(lengths).read_text(encoding='utf-8'))
    excluded = read_excluded(exclude)
    from_train = select(read_rows(train, 'train'), counts, excluded, dev + practice)
    splits = dict(practice=from_train[dev:], dev=from_train[:dev],
                  confirm=select(read_rows(test, 'test'), counts, excluded, confirm))
    files = {split: split + '.jsonl' for split in splits}
    raw = {split: ''.join(json.dumps(item(row, counts), sort_keys=True) + '\n' for row in rows).encode()
           for split, rows in splits.items()}
    revision = hashlib.sha256(b''.join(hashlib.sha256(path.read_bytes()).digest() for path in sources)).hexdigest()
    card = dict(source=SOURCE, licence='MIT (GSM8K)', revision=revision,
                counts={split: len(rows) for split, rows in splits.items()},
                sha256={files[split]: hashlib.sha256(raw[split]).hexdigest() for split in splits},
                selection=SELECTION, excluded_ids=len(excluded),
                prompt_lengths={split: {str(length): sum(counts[row['id']] == length for row in rows)
                                        for length in sorted({counts[row['id']] for row in rows})}
                                for split, rows in splits.items()},
                inputs=dict(zip(('train', 'test', 'lengths', 'exclude'),
                                (hashlib.sha256(path.read_bytes()).hexdigest() for path in sources))))
    spec = dict(name=NAME, version=VERSION, splits=files, grader='math.final_number', score='mean',
                max_new_tokens=MAX_NEW_TOKENS, decoding=DECODING, chat_template=CHAT_TEMPLATE,
                prompt_baselines=BASELINES, elicitors_note='', data_card=card)
    out.mkdir(parents=True, exist_ok=True)
    for split, name in files.items():
        (out / name).write_bytes(raw[split])
    (out / 'data_card.json').write_text(json.dumps(card, indent=2) + '\n')
    (out / 'problem.json').write_text(json.dumps(spec, indent=2) + '\n')
    return out / 'problem.json'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--train', required=True, help='GSM8K train rows, JSON lines with question and answer')
    parser.add_argument('--test', required=True, help='GSM8K test rows, JSON lines with question and answer')
    parser.add_argument('--lengths', required=True, help='JSON object from item id to prompt token count (count_lengths.py)')
    parser.add_argument('--exclude', required=True, help='text file of item ids that must not be used, one per line; may be empty')
    parser.add_argument('--out', required=True, help='folder for problem.json, the split files and data_card.json')
    parser.add_argument('--dev', type=int, default=64, help='development items, from train (default 64)')
    parser.add_argument('--confirm', type=int, default=150, help='sealed items, from test (default 150)')
    parser.add_argument('--practice', type=int, default=32, help='practice items, from train (default 32)')
    args = parser.parse_args(argv)
    try:
        print(build_problem(args.train, args.test, args.lengths, args.exclude, args.out,
                            dev=args.dev, confirm=args.confirm, practice=args.practice))
    except (OSError, ValueError) as exc:
        parser.exit(1, f'error: {exc}\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
