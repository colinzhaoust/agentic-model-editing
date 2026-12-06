"""The weight-editing tool on the toy model: effect, exact undo, placebo, neutral, refusals and composition."""
import copy
import json
import math
import random
import tempfile
import unittest
from pathlib import Path
from tests.framework_support import ROOT, cli
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing.registry import get


def rounded(value):
    """A nested structure with every float rounded to 10 places, for a hash that does not depend on the last digit."""
    if isinstance(value, float):
        return round(value, 10) + 0.0
    if isinstance(value, dict):
        return {k: rounded(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [rounded(v) for v in value]
    return value

E0 = [1.] + [0.] * 11
HABIT, FRAGILE = 'signal B strength 2 habit', 'signal A strength 1 neutral'
STEP = {'tool': 'weights.remove_direction', 'args': {'vector': E0, 'layer': 1, 'columns': [0]}}


def replies(subject, prompts=(HABIT, FRAGILE)):
    return [reply.text for reply in subject.generate(list(prompts))]


class ToyWeightEditTests(unittest.TestCase):
    def test_declared_like_the_brief_says(self):
        c = get('weights.remove_direction', 'tool')
        self.assertEqual((c.version, c.kind, c.placebo, c.neutral, c.cost), ('1-A', 'edit', 'random_direction', {'strength': 0.0}, 0))
        self.assertEqual(c.schema['required'], ['vector', 'layer'])
        strength = c.schema['properties']['strength']
        self.assertEqual((strength['default'], strength['minimum'], strength['maximum']), (1.0, -100, 100))
        self.assertIsNone(c.schema['properties']['columns']['default'])
        self.assertEqual(c.backends, ('fake', 'hf'))

    def test_the_edit_changes_a_toy_reply_and_undo_is_exact(self):
        subject = FakeSubject()
        matrix, fingerprint, before = copy.deepcopy(subject.mlp_out), subject.fingerprint(), replies(subject)
        states = subject.read_residual([HABIT, FRAGILE], 3)
        self.assertEqual(before, ['A', 'A'])
        edit = get('weights.remove_direction').call(subject, **STEP['args'])
        self.assertEqual(subject.mlp_out, matrix)                       # building the edit writes nothing
        with subject.edited(edit):
            self.assertEqual(replies(subject), ['B', 'A'])               # the habit item is repaired, the other untouched
            self.assertEqual(subject.mlp_out[1][0], [0., -4.])           # 4 - 1 * 1 * 4 in column 0 only
            self.assertNotEqual(subject.fingerprint(), fingerprint)
            self.assertEqual(subject.stack(), [dict(op='weights', layer=1, vector=E0, strength=1.0, columns=[0])])
        self.assertEqual(subject.mlp_out, matrix)
        self.assertEqual(subject.fingerprint(), fingerprint)
        self.assertEqual(replies(subject), before)
        self.assertEqual(subject.read_residual([HABIT, FRAGILE], 3), states)     # bit-identical activations again

    def test_strength_is_a_multiple_of_the_removed_component(self):
        subject = FakeSubject()
        expected = {1.0: -2.0, 6.0: -22.0, -1.0: 6.0}      # answer logit after layer 1: -2 + 4 - 4 * strength
        for strength, value in expected.items():
            with subject.edited(subject.edit_weights(1, E0, strength, [0])):
                self.assertEqual(subject.read_residual([HABIT], 1)[0][0], value)
        with subject.edited(subject.edit_weights(1, [3.] + [0.] * 11, 1.0, [0])):      # only the orientation matters
            self.assertEqual(subject.read_residual([HABIT], 1)[0][0], -2.0)

    def test_every_column_keeps_the_toy_pair_balanced(self):
        subject = FakeSubject()
        before = subject.read_residual([HABIT], 3)
        with subject.edited(subject.edit_weights(1, E0, 1.0)):
            self.assertEqual(subject.mlp_out[1][0], [0., 0.])
            self.assertEqual(subject.read_residual([HABIT], 3), before)
            self.assertEqual(subject.stack()[0]['columns'], None)
        with subject.edited(subject.edit_weights(1, E0, 1.0, [1, 0, 1])):      # sorted, duplicates dropped
            self.assertEqual(subject.stack()[0]['columns'], [0, 1])

    def test_neutral_strength_writes_nothing(self):
        subject = FakeSubject()
        matrix, before = copy.deepcopy(subject.mlp_out), replies(subject)
        with subject.edited(subject.edit_weights(1, E0, 0.0, [0])):
            self.assertEqual(subject.mlp_out, matrix)
            self.assertEqual(replies(subject), before)
        with subject.edited(subject.edit_weights(1, E0, 0, [0])):
            self.assertEqual(subject.mlp_out, matrix)

    def test_bad_arguments_are_refused_before_anything_is_written(self):
        subject = FakeSubject()
        matrix = copy.deepcopy(subject.mlp_out)
        cases = [(dict(vector=[0.] * 12), 'all zeros'), (dict(vector=[1.] * 11), '12 finite numbers'),
                 (dict(vector=[float('nan')] + [0.] * 11), '12 finite numbers'), (dict(vector=[float('inf')] + [0.] * 11), '12 finite numbers'),
                 (dict(vector=[True] + [0.] * 11), '12 finite numbers'), (dict(strength=float('nan')), 'strength must be a finite number'),
                 (dict(strength='6'), 'strength must be a finite number'), (dict(columns=[]), 'nonempty'),
                 (dict(columns=[2]), r'columns must be in \[0, 1\]'), (dict(columns=[-1]), r'columns must be in \[0, 1\]'),
                 (dict(columns=[0.0]), 'columns must be integers'), (dict(columns=[True]), 'columns must be integers'),
                 (dict(layer=4), r'layer must be in \[0, 3\]'), (dict(layer=1.0), 'layer must be in')]
        for change, message in cases:
            args = dict(dict(layer=1, vector=E0, strength=1.0, columns=[0]), **change)
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, message):
                subject.edit_weights(**args)
        self.assertEqual(subject.mlp_out, matrix)
        tool = get('weights.remove_direction')
        for change in (dict(strength=101.), dict(strength=-101.), dict(columns=[0.5]), dict(columns='0'), dict(layer=-1),
                       dict(vector=[float('inf')] + [0.] * 11)):
            with self.subTest(schema=change), self.assertRaises(ValueError):
                tool.call(subject, **dict(STEP['args'], **change))
        with self.assertRaisesRegex(ValueError, 'required argument missing; supply layer'):
            tool.call(subject, vector=E0)

    def test_placebo_keeps_norm_layer_columns_and_strength(self):
        from agentic_model_editing.policy import placebo_policy
        step = {'tool': 'weights.remove_direction', 'args': {'vector': [3., 4.] + [0.] * 10, 'layer': 1, 'strength': 6.0, 'columns': [0]}}
        placebo, notes = placebo_policy([step], random.Random(3), dict(n_layers=4, n_heads=2, d_model=12))
        self.assertEqual(notes, [])
        args = placebo[0]['args']
        self.assertEqual((args['layer'], args['strength'], args['columns']), (1, 6.0, [0]))
        self.assertNotEqual(args['vector'], step['args']['vector'])
        self.assertTrue(math.isclose(math.sqrt(sum(x * x for x in args['vector'])), 5.0, abs_tol=1e-9))
        other, _ = placebo_policy([step], random.Random(4), None)
        self.assertNotEqual(other[0]['args']['vector'], args['vector'])

    def test_the_checker_accepts_the_tool_and_the_referee_separates_it_from_its_placebo(self):
        from agentic_model_editing import run
        from agentic_model_editing.checks import check_tool
        report = check_tool('weights.remove_direction').assert_ok()
        self.assertEqual([c['status'] for c in report.checks].count('PASS'), 10)
        with tempfile.TemporaryDirectory() as tmp:
            record = run(problem='toy.habit', controller={'name': 'fixed', 'args': {'policy': [STEP]}}, out=tmp)
        self.assertEqual(record['verdict']['means'], dict(unedited=0.6, edit=1.0, placebo=0.6, best_prompt=0.75))
        self.assertTrue(record['verdict']['claim'])
        self.assertEqual(record['controls']['placebo']['recipe']['policy'][0]['args']['columns'], [0])
        self.assertEqual(record['fingerprints']['before'], record['fingerprints']['after'])

    def test_weight_edits_compose_with_other_edits_and_unwind_in_reverse(self):
        subject = FakeSubject()
        matrix, fingerprint = copy.deepcopy(subject.mlp_out), subject.fingerprint()
        steer = subject.add_to_residual(1, [-1.] + [0.] * 11, 1.0)
        first, second = subject.edit_weights(1, E0, 1.0, [0]), subject.edit_weights(1, E0, 1.0, [1])
        with subject.edited(steer, first, second):
            self.assertEqual(subject.mlp_out[1][0], [0., 0.])
            self.assertEqual([entry['op'] for entry in subject.stack()], ['add', 'weights', 'weights'])
            self.assertEqual(subject.read_residual([HABIT], 1)[0][0], 1.0)       # -2 + 4 + 0 from the MLP - 1 from steering
            subject.pop()                                                          # the last weight edit goes first
            self.assertEqual(subject.mlp_out[1][0], [0., -4.])
            self.assertEqual(subject.read_residual([HABIT], 1)[0][0], -3.0)
        self.assertEqual(subject.mlp_out, matrix)
        self.assertEqual(subject.fingerprint(), fingerprint)
        with self.assertRaises(RuntimeError):
            with subject.edited(subject.edit_weights(1, E0, 2.0, [0])):
                raise RuntimeError('a failure while the weights are edited')
        self.assertEqual(subject.mlp_out, matrix)

    def test_a_routed_weight_edit_is_applied_only_while_its_cohort_is_generated(self):
        from agentic_model_editing.problems import habit
        from agentic_model_editing.session import evaluate_policy

        seen = []

        class Watching(FakeSubject):
            def generate(self, prompts, **kwargs):
                seen.append((list(self.mlp_out[1][0]), list(prompts)))
                return super().generate(prompts, **kwargs)

        problem = habit()
        route = {'route': {'score': {'tool': 'text.bow_score', 'args': {'vocabulary': ['habit'], 'weights': [1.], 'field': 'last_user_message'}},
                           'threshold': 0.6, 'above': [STEP], 'below': []}}
        subject = Watching()
        result = evaluate_policy(subject, problem, route, 'dev')
        self.assertEqual(len(seen), 2)                                   # one generation per leaf cohort
        for column, prompts in seen:
            edited = column == [0., -4.]
            self.assertIn(column, ([0., -4.], [4., -4.]))
            self.assertTrue(all(('habit' in prompt) == edited for prompt in prompts))
        self.assertEqual(result['mean'], 1.0)
        self.assertEqual(subject.mlp_out[1][0], [4., -4.])
        self.assertEqual(subject.stack(), [])
        plain = evaluate_policy(FakeSubject(), problem, [], 'dev')
        untouched = [i for i, leaf in enumerate(result['leaves']) if leaf == []]
        self.assertTrue(untouched)
        self.assertEqual([result['replies'][i] for i in untouched], [plain['replies'][i] for i in untouched])

    def test_the_unedited_toy_model_computes_what_it_did(self):
        # The digest was taken from version 0.7.2, before the toy model had an MLP matrix: logits, the residual
        # after every layer and the replies, unedited and under five older edits, for three seeds.
        import hashlib
        prompts = ['signal B strength 2 habit', 'signal A strength 1 neutral', 'signal B strength 0.8 habit [clean]',
                   'Choose A or B: signal A strength 8.0 neutral', 'Focus signal B strength 2 habit', 'no grammar here',
                   [{'role': 'user', 'content': 'signal B strength 0 habit'}]]
        rows = []
        for seed in (0, 1, 7):
            subject = FakeSubject(seed)
            def observe():
                return [subject.read_logits(prompts, ['A', 'B']), [subject.read_residual(prompts, layer) for layer in range(4)],
                        [reply.text for reply in subject.generate(prompts)]]
            rows.append(observe())
            for edit in (subject.set_system('Focus'), subject.scale_head(1, 0, 0.5), subject.bias_logits({'B': 0.5}),
                         subject.edit_residual(1, 'add', [-1.] + [0.] * 11, 4.), subject.edit_residual(2, 'project_out', [1.] * 12)):
                with subject.edited(edit):
                    rows.append(observe())
        # Floats are rounded to 10 places before hashing: Python 3.12 sums floats with compensation, which can move
        # the last digit, and that is not a change of what the toy model computes.
        self.assertEqual(hashlib.sha256(json.dumps(rounded(rows), sort_keys=True).encode()).hexdigest(),
                         '5f18acc308c3dcd0bfba42953a7482afa2cb95be6e56e332326c28b7086fcd77')
        self.assertEqual(FakeSubject().read_logits([HABIT, FRAGILE], ['A', 'B']), [{'A': 2.0402, 'B': -2.0402}, {'A': 1.0201, 'B': -1.0201}])
        self.assertEqual(FakeSubject.revision, 'v1')

    def test_commands_show_the_tool(self):
        described = cli('describe', 'weights.remove_direction')
        self.assertEqual(described.returncode, 0, described.stderr)
        self.assertIn('weights.remove_direction (tool) 1-A', described.stdout)
        self.assertIn('placebo: random_direction', described.stdout)
        step = json.loads(described.stdout.splitlines()[-1][len('example: '):])
        self.assertEqual(step, STEP)
        listed = cli('list', 'tools').stdout
        self.assertIn('weights.remove_direction', listed)
        self.assertEqual(len(listed.splitlines()), 17)
        checked = cli('check', 'weights.remove_direction')
        self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
        self.assertIn('Summary: 10 passed, 0 failed, 1 warned', checked.stdout)
        with tempfile.TemporaryDirectory() as tmp:
            ran = cli('run', '--policy', json.dumps([STEP]), '--out', Path(tmp) / 'run')
        self.assertEqual(ran.returncode, 0, ran.stderr)
        self.assertIn('policy: weights.remove_direction(columns=indices[1], layer=1, vector=vector[12])', ran.stdout)
        self.assertIn('claim: yes', ran.stdout)
        self.assertIn('`weights.remove_direction`', (ROOT / 'docs/catalogue.md').read_text())
        self.assertTrue((ROOT / 'docs/builtins/weights.remove_direction.md').is_file())


if __name__ == '__main__':
    unittest.main()
