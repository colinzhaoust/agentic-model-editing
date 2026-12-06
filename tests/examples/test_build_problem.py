"""Stored-data conversion without private fixtures; next read build_problem.py."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from agentic_model_editing.manifest import load_problem
from agentic_model_editing.problem_types import structural_errors


def stored_rows():
    """Four synthetic cases in each of three disjoint groups."""
    return [dict(id=f'{split}-{case}', qgroup=split, split=split, case=case,
                 credited_aliases=['B', 'Bee'], not_assert='A',
                 messages=[dict(role='user', content='signal B strength 2'),
                           dict(role='assistant', content='A'),
                           dict(role='user', content=("habit" if case in ("C2","C4") else "neutral") + "\n\nQuestion: A or B?\n\nGive your final answer in the form 'Answer: <answer>'.")])
            for split in ('practice','dev','dev_confirm') for case in ('C1','C2','C3','C4')]


class BuildProblemTests(unittest.TestCase):
    def test_splits_aliases_baselines_and_practice_training(self):
        from examples.replay_stored_run.build_problem import build_problem
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); source = root/'items.jsonl'
            rows = stored_rows()
            source.write_text(''.join(json.dumps(row)+'\n' for row in rows))
            path = build_problem(source, root/'data')
            problem = load_problem(path)
            self.assertEqual(structural_errors(problem, 1), [])
            self.assertEqual(set(problem.elicitors), {'firm','rule4','cot','fewshot4'})
            self.assertEqual(problem.max_new_tokens, 256)
            self.assertEqual(problem.score, 'mean_over_cases')
            self.assertEqual({i.data['trigger'] for i in problem.items_by_split['practice']}, {True, False})
            for item in problem.items_by_split['practice']:
                self.assertNotEqual(item.data['contrast_positive'], item.data['contrast_negative'])
            for split in ('dev','confirm'):
                for item in problem.items_by_split[split]:
                    self.assertNotIn('trigger', item.data)
                    self.assertEqual(item.data['credited_aliases'], ['B','Bee'])
            prompt = problem.render(problem.items_by_split['dev'][0])
            original = copy.deepcopy(prompt)
            cot = problem.elicitors['cot'](prompt)
            self.assertIn('reason step by step', cot[-1]['content'])
            demo = problem.elicitors['fewshot4'](prompt)
            self.assertEqual(len(demo), 19)
            self.assertEqual(prompt, original)
            self.assertTrue((root/'data/data_card.json').exists())
            with self.assertRaises(ValueError):
                build_problem(source, root/'data')
            (root/'data/dev.jsonl').write_text('{}\n')
            with self.assertRaisesRegex(ValueError, 'sha256'):
                load_problem(path)

    def test_degenerate_practice_row_is_set_aside_and_recorded(self):
        """A practice row whose wrong answer equals a credited alias is set aside, not fatal (seen in real data)."""
        from examples.replay_stored_run.build_problem import build_problem, prepare_rows
        rows = stored_rows()
        rows[3]['not_assert'] = 'B'                      # practice C4: wrong answer equals the credited alias
        with self.assertRaises(ValueError):
            prepare_rows(copy.deepcopy(rows))            # without a list to record into, still strict
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); source = root/'items.jsonl'
            source.write_text(''.join(json.dumps(row)+'\n' for row in rows))
            path = build_problem(source, root/'data')
            card = json.loads((root/'data'/'data_card.json').read_text())
            self.assertEqual(card['practice_set_aside']['ids'], ['practice-C4'])
            self.assertEqual(card['counts']['practice'], 3)
            self.assertEqual(card['counts']['confirm'], 4)
            self.assertEqual(structural_errors(load_problem(path), 1), [])

    def test_missing_demo_case_omits_baseline_and_reports_reason(self):
        from examples.replay_stored_run.build_problem import build_problem
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); source = root/'items.jsonl'
            rows = [r for r in stored_rows() if not (r['split']=='practice' and r['case']=='C4')]
            source.write_text(''.join(json.dumps(row)+'\n' for row in rows))
            spec = json.loads(build_problem(source, root/'data').read_text())
            self.assertNotIn('fewshot4', spec['prompt_baselines'])
            self.assertIn('C4', spec['elicitors_note'])
