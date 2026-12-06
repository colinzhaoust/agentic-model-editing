"""The shipped loops.gsm8k problem and the published weight edit beside it are intact; next read the data README."""
import hashlib
import json
import math
import unittest
from tests.framework_support import ROOT
from agentic_model_editing.manifest import load_problem
from agentic_model_editing.policy import load_policy
from agentic_model_editing.problem_types import baseline_of

DATA = ROOT/'data/loops_gsm8k/qwen3.5-0.8b'


def rows(path):
    return [json.loads(line) for line in path.read_text().split('\n') if line.strip()]


class LoopsGsm8kDataTests(unittest.TestCase):
    def test_split_files_match_the_data_card(self):
        card = json.loads((DATA/'data_card.json').read_text())
        self.assertIn('GSM8K', card['source'])
        self.assertIn('MIT', card['licence'])
        self.assertEqual(card['counts'], dict(practice=32, dev=64, confirm=150))
        for split, count in card['counts'].items():
            raw = (DATA/(split+'.jsonl')).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), card['sha256'][split+'.jsonl'], split)
            self.assertEqual(len(rows(DATA/(split+'.jsonl'))), count, split)

    def test_items_are_disjoint_single_questions_with_a_numeric_gold(self):
        seen = set()
        for split in ('practice', 'dev', 'confirm'):
            for row in rows(DATA/(split+'.jsonl')):
                self.assertNotIn(row['id'], seen)
                seen.add(row['id'])
                self.assertEqual(row['group'], row['id'])
                self.assertTrue(row['id'].startswith('gsm8k-test-' if split == 'confirm' else 'gsm8k-train-'), row['id'])
                float(row['gold'])
                self.assertEqual([m['role'] for m in row['messages']], ['user'])
                self.assertTrue(row['messages'][0]['content'].endswith('put your final answer within \\boxed{}.'))

    def test_the_problem_loads_with_its_switch_baselines(self):
        problem = load_problem(DATA/'problem.json')
        self.assertEqual(problem.max_new_tokens, 16384)
        self.assertEqual(problem.chat_template, {'enable_thinking': True})
        self.assertTrue(problem.decoding['do_sample'])
        self.assertEqual(problem.decoding['presence_penalty'], 1.5)
        self.assertEqual(set(problem.elicitors), {'rep1.1', 'brief', 'think_off'})
        self.assertEqual(baseline_of(problem.elicitors['think_off']).chat_template, {'enable_thinking': False})
        self.assertEqual(baseline_of(problem.elicitors['rep1.1']).decoding, {'repetition_penalty': 1.1})
        self.assertEqual(len({i.group for i in problem.items_by_split['confirm']}), 150)

    def test_the_policy_is_two_masked_removals_of_a_unit_direction(self):
        policy = load_policy(str(DATA/'policy_wsp_released.json'))
        self.assertEqual([call['tool'] for call in policy], ['weights.remove_direction'] * 2)
        self.assertEqual([call['args']['layer'] for call in policy], [15, 19])
        for call in policy:
            args = call['args']
            self.assertEqual(args['strength'], 6.0)
            self.assertEqual(len(args['vector']), 1024)
            self.assertAlmostEqual(math.sqrt(sum(x * x for x in args['vector'])), 1.0, places=5)
            self.assertEqual(len(args['columns']), 64)
            self.assertEqual(args['columns'], sorted(set(args['columns'])))


if __name__ == '__main__':
    unittest.main()
