"""The scripts of examples/weight_edit_loops on tiny synthetic inputs; next read that folder's README.md."""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from tests.framework_support import ROOT, cli

FOLDER = ROOT / 'examples/weight_edit_loops'


def gsm8k(count, offset=0):
    return [dict(question=f'Tom has {i + offset} apples and buys 1,000 more. How many apples does he have?',
                 answer=f'He has {i + offset} + 1000 = <<{i + offset}+1000={i + offset + 1000}>>{i + offset + 1000}.\n#### {i + offset + 1000:,}')
            for i in range(count)]


def write_inputs(root, train=40, test=45, exclude=('gsm8k-train-0', 'gsm8k-test-44')):
    """Rows whose stated prompt lengths form groups of several sizes, some of them tied."""
    (root / 'train.jsonl').write_text(''.join(json.dumps(row) + '\n' for row in gsm8k(train)))
    (root / 'test.jsonl').write_text(''.join(json.dumps(row) + '\n' for row in gsm8k(test, 500)) + '\n')
    lengths = {f'gsm8k-train-{i}': 60 + i % 4 + (i % 8 == 7) for i in range(train)}      # 60: 10, 61: 10, 62: 10, 63: 5, 64: 5
    lengths.update({f'gsm8k-test-{i}': 70 + i % 3 for i in range(test)})                  # three groups of 15
    (root / 'lengths.json').write_text(json.dumps(lengths))
    (root / 'exclude.txt').write_text('# used before\n' + '\n'.join(exclude) + '\n\n')
    return lengths


class BuildProblemTests(unittest.TestCase):
    def test_a_row_may_hold_a_unicode_line_separator(self):
        """A question copied from the web can contain U+2028; only a newline ends a row."""
        from examples.weight_edit_loops.build_problem import read_rows
        from agentic_model_editing.manifest import read_jsonl
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'rows.jsonl'
            row = dict(question='Two lines\u2028in one question. How many?', answer='#### 2')
            path.write_text(json.dumps(row, ensure_ascii=False) + '\n' + json.dumps(row) + '\n', encoding='utf-8')
            self.assertEqual([r['question'] for r in read_rows(path, 'train')], [row['question']] * 2)
            self.assertEqual(read_jsonl(path), [row, row])

    def build(self, root, **counts):
        from examples.weight_edit_loops.build_problem import build_problem
        return build_problem(root / 'train.jsonl', root / 'test.jsonl', root / 'lengths.json', root / 'exclude.txt', root / 'out', **counts)

    def test_selection_follows_group_size_then_length_then_row_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            lengths = write_inputs(root)
            path = self.build(root, dev=12, practice=10, confirm=30)
            read = lambda split: [json.loads(line) for line in (root / 'out' / f'{split}.jsonl').read_text().splitlines()]
            dev, practice, confirm = read('dev'), read('practice'), read('confirm')
            # Train without row 0: lengths 61 and 62 have ten rows each, 60 has nine, 63 and 64 five each.
            self.assertEqual([row['id'] for row in dev],
                             [f'gsm8k-train-{i}' for i in range(40) if lengths[f'gsm8k-train-{i}'] == 61] + ['gsm8k-train-2', 'gsm8k-train-6'])
            self.assertEqual([row['id'] for row in practice],
                             [f'gsm8k-train-{i}' for i in range(40) if lengths[f'gsm8k-train-{i}'] == 62][2:] + ['gsm8k-train-4', 'gsm8k-train-8'])
            # Test without row 44 (length 72): 70 and 71 keep fifteen rows, and the tie goes to the shorter prompt.
            self.assertEqual([row['prompt_tokens'] for row in confirm], [70] * 15 + [71] * 15)
            self.assertEqual([row['id'] for row in confirm][:3], ['gsm8k-test-0', 'gsm8k-test-3', 'gsm8k-test-6'])
            used = {row['id'] for row in dev + practice + confirm}
            self.assertEqual(len(used), 52)                                          # no id twice, in or across splits
            self.assertFalse(used & {'gsm8k-train-0', 'gsm8k-test-44'})
            self.assertTrue(all(row['id'].startswith('gsm8k-train-') for row in dev + practice))
            self.assertTrue(all(row['id'].startswith('gsm8k-test-') for row in confirm))
            row = confirm[1]                                                         # test row 3: 503 apples
            self.assertEqual(row, dict(id='gsm8k-test-3', group='gsm8k-test-3', gold='1503', prompt_tokens=70, messages=[dict(
                role='user', content='Tom has 503 apples and buys 1,000 more. How many apples does he have?\n'
                                     'Please reason step by step, and put your final answer within \\boxed{}.')]))
            self.assertEqual(path, root / 'out' / 'problem.json')

    def test_manifest_matches_the_brief_and_loads(self):
        from agentic_model_editing import Baseline, Reply
        from agentic_model_editing.checks import check_problem
        from agentic_model_editing.manifest import file_component, load_problem
        from agentic_model_editing.problem_types import structural_errors
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_inputs(root)
            path = self.build(root, dev=12, practice=10, confirm=30)
            spec = json.loads(path.read_text())
            card = spec.pop('data_card')
            self.assertEqual(spec, dict(
                name='loops.gsm8k', version='1-A', splits=dict(practice='practice.jsonl', dev='dev.jsonl', confirm='confirm.jsonl'),
                grader='math.final_number', score='mean', max_new_tokens=16384,
                decoding={'do_sample': True, 'temperature': 0.6, 'top_p': 0.95, 'top_k': 20, 'presence_penalty': 1.5, 'seed': 0},
                chat_template={'enable_thinking': True},
                prompt_baselines={'rep1.1': {'decoding': {'repetition_penalty': 1.1}},
                                  'brief': {'system': 'Reason briefly and do not repeat yourself. Then give the final answer within \\boxed{}.'},
                                  'think_off': {'chat_template': {'enable_thinking': False}}},
                elicitors_note=''))
            self.assertEqual(card, json.loads((root / 'out' / 'data_card.json').read_text()))
            self.assertEqual(card['counts'], dict(practice=10, dev=12, confirm=30))
            for name, digest in card['sha256'].items():
                self.assertEqual(hashlib.sha256((root / 'out' / name).read_bytes()).hexdigest(), digest)
            self.assertEqual((card['excluded_ids'], card['prompt_lengths']['confirm']), (2, {'70': 15, '71': 15}))
            self.assertEqual(set(card['inputs']), {'train', 'test', 'lengths', 'exclude'})
            for key in ('source', 'licence', 'revision', 'selection'):
                self.assertTrue(card[key])
            problem = load_problem(path)
            self.assertEqual(structural_errors(problem), [])
            self.assertEqual(problem.elicitors['rep1.1'], Baseline(decoding={'repetition_penalty': 1.1}))
            self.assertEqual(problem.elicitors['think_off'], Baseline(chat_template={'enable_thinking': False}))
            self.assertEqual((problem.chat_template, problem.max_new_tokens, problem.score), ({'enable_thinking': True}, 16384, 'mean'))
            item = problem.items_by_split['confirm'][0]
            self.assertEqual((item.gold, item.group, item.id), ('1500', 'gsm8k-test-0', 'gsm8k-test-0'))
            self.assertEqual(problem.grade(item, Reply('<think>500 + 1000</think>The total is \\boxed{1,500}.')), 1.)
            self.assertEqual(problem.grade(item, Reply('500 + 1000 = 1500 and 500 + 1000 = 1500 and', 'length')), 0.)
            self.assertEqual(check_problem(file_component(path)).failures, [])
            ran = cli('run', '--problem-file', path, '--controller', 'null', '--all-baselines', '--out', root / 'run')
            self.assertEqual(ran.returncode, 0, ran.stderr)                          # the toy model answers A; the plumbing is what runs
            for name in ('rep1.1', 'brief', 'think_off'):
                self.assertIn(name, ran.stdout)

    def test_same_inputs_same_bytes_and_refusals(self):
        from examples.weight_edit_loops.build_problem import build_problem, gold_of, read_excluded
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_inputs(root)
            first = self.build(root, dev=12, practice=10, confirm=30)
            files = {path.name: path.read_bytes() for path in first.parent.iterdir()}
            self.assertEqual(set(files), {'problem.json', 'practice.jsonl', 'dev.jsonl', 'confirm.jsonl', 'data_card.json'})
            with self.assertRaisesRegex(ValueError, 'already holds a problem.json'):
                self.build(root, dev=12, practice=10, confirm=30)
            args = (root / 'train.jsonl', root / 'test.jsonl', root / 'lengths.json', root / 'exclude.txt')
            build_problem(*args, root / 'again', dev=12, practice=10, confirm=30)
            self.assertEqual({path.name: path.read_bytes() for path in (root / 'again').iterdir()}, files)
            with self.assertRaisesRegex(ValueError, 'asked for 40 rows and only 39 are left'):
                build_problem(*args, root / 'many', dev=30, practice=10, confirm=30)
            with self.assertRaisesRegex(ValueError, 'must be positive whole numbers'):
                build_problem(*args, root / 'none', dev=0)
            lengths = json.loads((root / 'lengths.json').read_text())
            del lengths['gsm8k-test-7']
            (root / 'short.json').write_text(json.dumps(lengths))
            with self.assertRaisesRegex(ValueError, 'no whole-number entry for 1 rows, the first is gsm8k-test-7'):
                build_problem(args[0], args[1], root / 'short.json', args[3], root / 'short', dev=12, practice=10, confirm=30)
            self.assertFalse((root / 'short' / 'problem.json').exists())
            self.assertEqual(read_excluded(root / 'exclude.txt'), {'gsm8k-train-0', 'gsm8k-test-44'})
            self.assertEqual(gold_of(dict(id='x', answer='3 + 4 = 7\n#### 1,234,567')), '1234567')
            self.assertEqual(gold_of(dict(id='x', answer='#### -3.5 ')), '-3.5')
            for answer in ('no marker 7', '#### seven'):
                with self.assertRaises(ValueError):
                    gold_of(dict(id='x', answer=answer))

    def test_command_line_runs_with_the_standard_library_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_inputs(root)
            command = [sys.executable, '-I', str(FOLDER / 'build_problem.py'), '--train', str(root / 'train.jsonl'), '--test', str(root / 'test.jsonl'),
                       '--lengths', str(root / 'lengths.json'), '--exclude', str(root / 'exclude.txt'), '--out', str(root / 'out'),
                       '--dev', '12', '--practice', '10', '--confirm', '30']
            done = subprocess.run(command, capture_output=True, text=True, cwd=tmp)      # isolated: the package is not importable
            self.assertEqual((done.returncode, done.stdout.strip()), (0, str(root / 'out' / 'problem.json')), done.stderr)
            again = subprocess.run(command, capture_output=True, text=True, cwd=tmp)
            self.assertEqual(again.returncode, 1)
            self.assertIn('error: ', again.stderr)
            self.assertNotIn('Traceback', again.stderr)
        for name in ('build_problem.py', 'build_policy.py'):
            source = (FOLDER / name).read_text()
            self.assertNotIn('agentic_model_editing', source)
            self.assertNotIn('import torch', source)


class BuildPolicyTests(unittest.TestCase):
    EDIT = {'strength': 6.0, 'layers': {'19': {'vector': [0.25] * 12, 'columns': [1, 0]},
                                        '3': {'vector': [1.0] + [0.0] * 11, 'columns': [0]}}}

    def test_one_call_per_layer_in_ascending_order(self):
        from examples.weight_edit_loops.build_policy import build_policy
        from agentic_model_editing.policy import placebo_policy, validate_policy
        import random
        policy = build_policy(self.EDIT)
        self.assertEqual(policy, [
            {'tool': 'weights.remove_direction', 'args': {'vector': [1.0] + [0.0] * 11, 'layer': 3, 'strength': 6.0, 'columns': [0]}},
            {'tool': 'weights.remove_direction', 'args': {'vector': [0.25] * 12, 'layer': 19, 'strength': 6.0, 'columns': [0, 1]}}])
        self.assertEqual(validate_policy(policy, 'hf'), policy)
        placebo, notes = placebo_policy(policy, random.Random(0), dict(n_layers=24, n_heads=8, d_model=12))
        self.assertEqual((notes, [call['args']['columns'] for call in placebo]), ([], [[0], [0, 1]]))
        every = build_policy({'strength': 1, 'layers': {'0': {'vector': [1, 2]}}})   # no columns: every column
        self.assertEqual(every, [{'tool': 'weights.remove_direction', 'args': {'vector': [1.0, 2.0], 'layer': 0, 'strength': 1.0}}])

    def test_bad_edits_are_refused(self):
        from examples.weight_edit_loops.build_policy import build_policy
        good = self.EDIT['layers']['3']
        for edit in ({'strength': 6.0}, {'strength': 6.0, 'layers': {}}, {'strength': 'six', 'layers': {'3': good}},
                     {'strength': float('nan'), 'layers': {'3': good}}, {'strength': 6.0, 'layers': {'three': good}},
                     {'strength': 6.0, 'layers': {'3': good, '03': good}}, {'strength': 6.0, 'layers': {'3': {'columns': [0]}}},
                     {'strength': 6.0, 'layers': {'3': {'vector': [], 'columns': [0]}}}, {'strength': 6.0, 'layers': {'3': {'vector': [1.0, 'x']}}},
                     {'strength': 6.0, 'layers': {'3': {'vector': [1.0], 'columns': []}}}, {'strength': 6.0, 'layers': {'3': {'vector': [1.0], 'columns': [0.5]}}},
                     {'strength': 6.0, 'layers': {'3': {'vector': [1.0], 'columns': [-1]}}}, {'strength': 6.0, 'layers': {'3': dict(good, dose=1)}},
                     {'strength': 6.0, 'layers': {'3': good}, 'model': 'x'}, [good]):
            with self.subTest(edit=str(edit)[:80]), self.assertRaises(ValueError):
                build_policy(edit)

    def test_the_written_policy_runs_through_the_referee_on_the_toy_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'edit.json').write_text(json.dumps({'strength': 1.0, 'layers': {'1': {'vector': [2.0] + [0.0] * 11, 'columns': [0]},
                                                                                    '0': {'vector': [0.0, 1.0] + [0.0] * 10, 'columns': [1, 0]}}}))
            command = [sys.executable, '-I', str(FOLDER / 'build_policy.py'), '--edit', str(root / 'edit.json'), '--out', str(root / 'policy.json')]
            done = subprocess.run(command, capture_output=True, text=True, cwd=tmp)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn('2 calls of weights.remove_direction, layers 0, 1', done.stdout)
            policy = json.loads((root / 'policy.json').read_text())
            self.assertEqual([call['args']['layer'] for call in policy], [0, 1])
            ran = cli('run', '--problem', 'toy.habit', '--policy', root / 'policy.json', '--json', '--out', root / 'run')
            self.assertEqual(ran.returncode, 0, ran.stderr)
            record = json.loads(ran.stdout)
            self.assertEqual(record['policy'], policy)
            self.assertEqual((record['verdict']['means']['edit'], record['verdict']['claim']), (1.0, True))
            self.assertEqual([call['args']['layer'] for call in record['controls']['placebo']['recipe']['policy']], [0, 1])
            (root / 'edit.json').write_text('{"strength": 6.0}')
            refused = subprocess.run(command, capture_output=True, text=True, cwd=tmp)
            self.assertEqual(refused.returncode, 1)
            self.assertIn('error: the edit must be an object with exactly the keys strength and layers', refused.stderr)


class ReadmeTests(unittest.TestCase):
    def test_readme_names_every_script_and_states_the_result_with_its_record(self):
        text = (FOLDER / 'README.md').read_text()
        for name in ('count_lengths.py', 'build_problem.py', 'build_policy.py', 'weights.remove_direction', 'math.final_number',
                     '--all-baselines', '--batch-size', 'rep1.1', 'brief', 'think_off'):
            self.assertIn(name, text)
        self.assertNotIn('has not been run', text)
        self.assertIn('no claim', text)
        record = json.loads((ROOT / 'results/benchmarks/fixed-wsp_released-seed7-loops-gsm8k-qwen3.5-0.8b.json').read_text())
        means = record['verdict']['means']
        for value in (means['edit'], means['unedited'], means['placebo'], means['best_prompt']):
            self.assertIn(f'{value:.3f}', text)
        low, high = record['verdict']['comparisons']['best_prompt']['interval']
        self.assertIn(f'[{100 * low:.1f}, +{100 * high:.1f}]'.replace('-', '−'), text)


if __name__ == '__main__':
    unittest.main()
