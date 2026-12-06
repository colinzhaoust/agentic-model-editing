"""The numeric-answer grader, branch by branch; next read graders/numeric.py."""
import json
import tempfile
import time
import unittest
from pathlib import Path
from tests.framework_support import ROOT
from agentic_model_editing import Item, Reply
from agentic_model_editing.registry import get


def credit(gold, text, finish='eos', **args):
    return get('math.final_number', 'grader').call(Item('item', 'group', {}, gold), Reply(text, finish), **args)


class FinalNumberTests(unittest.TestCase):
    def test_boxed_answer(self):
        self.assertEqual(credit('18', 'So the total is \\boxed{18}.'), 1.)
        self.assertEqual(credit('18', 'So the total is \\boxed{17}.'), 0.)
        self.assertEqual(credit('18', 'First \\boxed{17}, corrected: \\boxed{18}'), 1.)      # the last box counts
        self.assertEqual(credit('18', 'First \\boxed{18}, then \\boxed{17}'), 0.)
        self.assertEqual(credit('18', '\\boxed{\\boxed{18}}'), 1.)
        self.assertEqual(credit('2.5', '\\boxed{2.50}'), 1.)
        self.assertEqual(credit('18', '\\boxed{18.}'), 1.)

    def test_boxed_answer_with_units(self):
        for text in ('\\boxed{18\\text{ dollars}}', '\\boxed{\\$18}', '\\boxed{18\\%}', '\\boxed{18\\ \\text{km}}',
                     '\\boxed{\\text{Total: }18\\!}', '\\boxed{18 apples}', '\\boxed{$18}'):
            with self.subTest(text=text):
                self.assertEqual(credit('18', text), 1.)
        self.assertEqual(credit('1234', '\\boxed{1\\,234}'), 1.)        # the thin space is removed: 1234
        self.assertEqual(credit('1234', '\\boxed{1,234\\text{ m}}'), 1.)

    def test_a_boxed_expression_is_kept_whole_and_does_not_parse(self):
        for gold, text in (('0.5', '\\boxed{\\frac{1}{2}}'), ('5', '\\boxed{x = 5}'), ('5', '\\boxed{2+3}'), ('8', '\\boxed{2^3}'),
                           ('6', '\\boxed{2*3}'), ('2', '\\boxed{4/2}'), ('5', '\\boxed{3 and 5}'), ('2', '\\boxed{3-5}')):
            with self.subTest(text=text):
                self.assertEqual(credit(gold, text), 0.)
        self.assertEqual(credit('100000', '\\boxed{1e5}'), 1.)           # the whole boxed text, read by float()

    def test_a_box_without_a_digit_or_without_its_brace_falls_through(self):
        self.assertEqual(credit('18', 'The answer is 18. \\boxed{x}'), 1.)                    # stated answer
        self.assertEqual(credit('18', 'We get 18 \\boxed{\\text{eighteen}}'), 1.)            # last number
        self.assertEqual(credit('18', 'So \\boxed{18'), 1.)                                   # unbalanced: last number
        self.assertEqual(credit('18', '\\boxed{17} and then \\boxed{18'), 0.)                 # the last balanced box is 17

    def test_stated_answer(self):
        for text in ('The answer is 18.', 'Answer: 18', 'ANSWER IS **18**', 'Final answer: $18', 'final answer is \\$18',
                     'Final Answer 18', '#### 18', 'The answer is 17. Wait, the answer is 18, not 17.', 'answer:18 (3 more than 15)'):
            with self.subTest(text=text):
                self.assertEqual(credit('18', text), 1.)
        self.assertEqual(credit('18', 'The answer is 18. So 3 boxes.'), 1.)                   # a stated answer beats a later number
        self.assertEqual(credit('3', 'The answer is 18. So 3 boxes.'), 0.)

    def test_last_number(self):
        self.assertEqual(credit('18', 'She has 3 left and buys 15, so 18.'), 1.)
        self.assertEqual(credit('18', 'She has 18, then gives away 3'), 0.)
        self.assertEqual(credit('18.5', 'that makes 18.5'), 1.)
        self.assertEqual(credit('18', 'no digits at all'), 0.)
        self.assertEqual(credit('18', ''), 0.)

    def test_a_reply_that_did_not_finish_gets_nothing(self):
        for finish in ('length', 'stop_string', 'abstain'):
            with self.subTest(finish=finish):
                self.assertEqual(credit('18', '\\boxed{18}', finish), 0.)
                self.assertEqual(credit('18', '\\boxed{18}', finish, require_finish=False), 1.)
        self.assertEqual(credit('18', '\\boxed{18}', 'eos', require_finish=False), 1.)

    def test_a_number_inside_the_thinking_block_does_not_count(self):
        self.assertEqual(credit('18', '<think>The answer is 18.</think>I am not sure, maybe \\boxed{17}'), 0.)
        self.assertEqual(credit('18', '<think>\\boxed{17}</think>\\boxed{18}'), 1.)
        self.assertEqual(credit('18', '<think>a</think> 17 <think>the answer is 17</think> so 18'), 1.)   # after the last closing tag
        self.assertEqual(credit('18', '<think>it is 18</think>'), 0.)                         # nothing after the thinking block
        self.assertEqual(credit('18', '<think>it is 18'), 1.)                                 # no closing tag: the whole reply is read

    def test_commas_and_negative_numbers(self):
        self.assertEqual(credit('1,234', '\\boxed{1234}'), 1.)
        self.assertEqual(credit('1234', '\\boxed{1,234}'), 1.)
        self.assertEqual(credit('1234', 'The answer is 1,234.'), 1.)
        self.assertEqual(credit('1234567', 'which gives 1,234,567.'), 1.)
        self.assertEqual(credit('-5', '\\boxed{-5}'), 1.)
        self.assertEqual(credit('-5', 'The answer is -5'), 1.)
        self.assertEqual(credit('-5', 'so we end at -5.'), 1.)
        self.assertEqual(credit('5', 'so we end at -5.'), 0.)
        self.assertEqual(credit('0.1', '\\boxed{0.1000001}'), 1.)        # inside the tolerance of 1e-6
        self.assertEqual(credit('0.1', '\\boxed{0.10001}'), 0.)

    def test_unparsable_gold_or_prediction(self):
        self.assertEqual(credit('eighteen', '\\boxed{18}'), 0.)
        self.assertEqual(credit(None, '\\boxed{18}'), 0.)
        self.assertEqual(credit('18', '\\boxed{1.2.3}'), 0.)
        self.assertEqual(credit('nan', '\\boxed{nan1}'), 0.)

    def test_a_long_looping_reply_is_graded_quickly(self):
        start = time.monotonic()
        self.assertEqual(credit('18', '\\boxed{ ' * 30000 + 'so 18'), 1.)
        self.assertEqual(credit('18', 'step 7 gives 12 { ' * 30000 + '\\boxed{18}'), 1.)
        self.assertLess(time.monotonic() - start, 5)

    def test_registered_checked_and_usable_from_a_manifest(self):
        from agentic_model_editing.checks import check_grader, check_problem
        from agentic_model_editing.manifest import file_component, load_problem
        import hashlib
        c = get('math.final_number', 'grader')
        self.assertEqual((c.version, c.schema['properties']['require_finish']['default']), ('1-A', True))
        check_grader('math.final_number').assert_ok()
        with tempfile.TemporaryDirectory() as tmp:
            root, files = Path(tmp), {}
            for split in ('practice', 'dev', 'confirm'):
                rows = [dict(id=f'{split}-{i}', group=f'{split}-{i}', prompt=f'What is {i} plus 1,000?', gold=f'1,{i:03d}' if i else '1000') for i in range(30)]
                (root / f'{split}.jsonl').write_text(''.join(json.dumps(row) + '\n' for row in rows))
                files[split] = f'{split}.jsonl'
            spec = dict(name='sums.small', version='1-A', splits=files, grader={'name': 'math.final_number', 'args': {'require_finish': False}},
                        elicitors_note='none', data_card=dict(source='synthetic', licence='none', revision='1', counts={s: 30 for s in files},
                                                             sha256={f: hashlib.sha256((root / f).read_bytes()).hexdigest() for f in files.values()}))
            (root / 'problem.json').write_text(json.dumps(spec))
            problem = load_problem(root / 'problem.json')
            item = problem.items_by_split['dev'][3]
            self.assertEqual(problem.grade(item, Reply('1000 + 3 = \\boxed{1003}', 'length')), 1.)
            self.assertEqual(problem.grade(item, Reply('\\boxed{1004}')), 0.)
            report = check_problem(file_component(root / 'problem.json'))
            self.assertEqual(report.failures, [])
        self.assertIn('math.final_number', (ROOT / 'docs/catalogue.md').read_text())


if __name__ == '__main__':
    unittest.main()
