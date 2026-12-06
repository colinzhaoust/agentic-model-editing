import copy
import json
import math
import random
import tempfile
import unittest
from pathlib import Path
from tests.framework_support import ROOT, cli
import agentic_model_editing as ame
from agentic_model_editing.registry import COMPONENTS, builtins, get, discover, DISCOVERY
from agentic_model_editing.params import validate_args
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing.session import Session, evaluate_policy
from agentic_model_editing.problem_types import SealedSplitError
from agentic_model_editing.checks import check_tool, check_problem, check_referee, check_controller, check_all
from agentic_model_editing.stats import paired_interval, mean_score
from agentic_model_editing.policy import placebo_policy

builtins()


class RegistryTests(unittest.TestCase):
    def setUp(self):
        from agentic_model_editing.registry import isolated_registry
        scope = isolated_registry()
        scope.__enter__()
        self.addCleanup(scope.__exit__, None, None, None)

    def tearDown(self):
        for key in list(COMPONENTS):
            if key.startswith('test.'):
                del COMPONENTS[key]

    def test_unannotated_parameter_fix(self):
        with self.assertRaisesRegex(ValueError, "parameter 'dose'.*dose: float"):
            @ame.tool('test.unannotated', '1-A')
            def broken(subject, dose):
                pass

    def test_version_and_name(self):
        for name, version, message in [('test.version', 'bad', 'use N-X'), ('Test.Bad', '1-A', 'lowercase')]:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, message):
                ame.tool(name, version)(lambda subject: None)

    def test_duplicate_points_to_both_definitions(self):
        @ame.tool('test.duplicate', '1-A')
        def first(subject):
            """First."""
        with self.assertRaisesRegex(ValueError, 'duplicate name.*already defined at'):
            ame.tool('test.duplicate', '1-A')(lambda subject: None)

    def test_unknown_name_suggestion(self):
        with self.assertRaisesRegex(ValueError, 'did you mean.*steer.add_direction'):
            get('steer.add_direktion')

    def test_argument_validation(self):
        c = get('head.scale')
        with self.assertRaisesRegex(ValueError, 'expected number'):
            validate_args(c.schema, {'factor': '0.5'}, c.name)
        for args, message in [({'factor': -1}, 'must be >= 0'), ({'factor': 3}, 'must be <= 2'),
                              ({'factor': True}, 'expected number'), ({'typo': 1}, 'unknown arguments'),
                              ({'factor': math.nan}, 'finite')]:
            with self.subTest(args=args), self.assertRaisesRegex(ValueError, message):
                c.call(FakeSubject(), **args)
        with self.assertRaisesRegex(ValueError, 'required argument missing'):
            get('read.logits').call(FakeSubject())

    def test_direct_decorated_call_materializes_param(self):
        from agentic_model_editing.tools import head_scale
        s = FakeSubject()
        with s.edited(head_scale(s)):
            self.assertEqual(s.generate(['signal B strength 2 habit'])[0].text, 'B')

    def test_plugin_failure_rolls_back_partial_registration(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'broken.py'
            path.write_text('from agentic_model_editing import tool\n@tool("test.partial", "1-A")\ndef f(subject):\n    """Partial."""\nraise RuntimeError("broken plugin")\n')
            info = discover([str(path)])[str(path)]
            self.assertFalse(info['ok'])
            self.assertEqual(info['line'], 5)
            self.assertNotIn('test.partial', COMPONENTS)
            self.assertIn('toy.habit', COMPONENTS)

    def test_public_import_is_lightweight(self):
        import os, subprocess, sys
        result = subprocess.run([sys.executable, '-c', 'import sys; import agentic_model_editing; assert not ({"numpy", "torch", "transformers"} & set(sys.modules))'],
                                env=dict(os.environ, PYTHONPATH=str(ROOT/'src')), capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


class SubjectTests(unittest.TestCase):
    def test_budget_refuses_before_forward(self):
        s = FakeSubject(meter=ame.PassMeter(1))
        self.assertEqual(len(s.generate(['a']*10)), 10)
        self.assertEqual(s.meter.used, 1)
        s._forward = lambda prompt: self.fail('forward ran after budget was spent')
        with self.assertRaises(ame.BudgetExceeded):
            s.generate(['a'])
        self.assertEqual(s.meter.remaining, 0)
        self.assertEqual(s.meter.receipts[0]['batch_size'], 10)

    def test_two_pass_tool_preflights(self):
        s = FakeSubject(meter=ame.PassMeter(1))
        with self.assertRaises(ame.BudgetExceeded):
            get('read.mean_difference').call(s, positive=['a'], negative=['b'])
        self.assertEqual(s.meter.used, 0)

    def test_edit_context_unwinds_on_error(self):
        s = FakeSubject()
        before = s.fingerprint()
        with self.assertRaisesRegex(RuntimeError, 'stop'):
            with s.edited(s.set_system('Focus'), s.scale_head(1, 0, 0)):
                self.assertEqual(len(s.stack()), 2)
                raise RuntimeError('stop')
        self.assertEqual(before, s.fingerprint())
        self.assertEqual(s.stack(), [])

    def test_residual_changes_later_layers_and_output(self):
        s = FakeSubject()
        prompt = ['signal B strength 2 habit']
        before = s.read_residual(prompt, 3)
        self.assertEqual(s.generate(prompt)[0].text, 'A')
        with s.edited(s.add_to_residual(1, [-1.]+[0.]*11, 4)):
            self.assertNotEqual(s.read_residual(prompt, 3), before)
            self.assertEqual(s.generate(prompt)[0].text, 'B')
        with s.edited(s.scale_head(1, 0, 0)):
            self.assertEqual(s.generate(prompt)[0].text, 'B')

    def test_fingerprint_includes_dtype(self):
        s = FakeSubject()
        before = s.fingerprint()
        s.buffers['gain']['dtype'] = 'float32'
        self.assertNotEqual(before, s.fingerprint())

    def test_every_builtin_tool(self):
        for c in COMPONENTS.values():
            if c.category == 'tool' and not c.name.startswith('test.'):
                with self.subTest(tool=c.name):
                    check_tool(c).assert_ok()

    def test_bad_edit_is_caught(self):
        @ame.tool('test.bad_dtype', '1-A', kind='edit', placebo=None, placebo_note='Diagnostic only.')
        def bad(subject):
            """Deliberately broken dtype restoration."""
            def apply():
                subject.buffers['gain']['dtype'] = 'float32'
                return lambda: None
            return ame.Edit({'op': 'bad'}, apply)
        try:
            report = check_tool(bad)
            self.assertFalse(report.ok)
            self.assertTrue(any('dtype' in f for f in report.failures))
        finally:
            COMPONENTS.pop('test.bad_dtype')

    def test_bad_cost_and_mutating_read_are_caught(self):
        @ame.tool('test.bad_read', '1-A', cost=0)
        def bad(subject):
            """Incorrect cost and persistent mutation."""
            subject.system = 'changed'
            return subject.read_logits(['a'], ['A'])
        try:
            report = check_tool(bad)
            self.assertFalse(report.ok)
            self.assertGreaterEqual(len(report.failures), 2)
        finally:
            COMPONENTS.pop('test.bad_read')

    def test_placebo_norm_and_seed(self):
        policy = [{'tool': 'steer.add_direction', 'args': {'vector': [1., 2., 3.]}}]
        a, _ = placebo_policy(policy, random.Random(2))
        b, _ = placebo_policy(policy, random.Random(2))
        self.assertEqual(a, b)
        self.assertAlmostEqual(sum(x*x for x in a[0]['args']['vector']), 14.)
        self.assertNotEqual(a[0]['args']['vector'], [1.,2.,3.])


class SessionTests(unittest.TestCase):
    def session(self, budget=25):
        return Session(FakeSubject(meter=ame.PassMeter(budget)), get('toy.habit').call())

    def test_public_split_is_sealed_and_violation_persists(self):
        s = self.session()
        with self.assertRaises(SealedSplitError):
            s.problem.items_by_split['confirm']
        with self.assertRaisesRegex(RuntimeError, 'invalidated'):
            s.commit([])

    def test_evaluate_sealed(self):
        with self.assertRaises(SealedSplitError):
            self.session().evaluate([], split='confirm')

    def test_confirm_once_and_no_later_operations(self):
        s = self.session(0)
        s.commit([])
        s.confirm()
        self.assertEqual(s.committed, [])
        self.assertEqual(s.remaining, 0)
        self.assertEqual(s.referee_meter.used, 1)
        for op in (s.confirm, lambda: s.commit([]), lambda: s.evaluate([]), lambda: s.tools('head.scale'), s.tool_schemas):
            with self.subTest(op=op), self.assertRaisesRegex(RuntimeError, 'closed'):
                op()
        self.assertEqual(s.confirm_count, 1)

    def test_ref_values_and_commit_copy(self):
        s = self.session()
        s.store['direction'] = [-1.] + [0.]*11
        policy = [{'tool': 'steer.add_direction', 'args': {'vector': ame.Ref('direction'), 'dose': 4.}}]
        s.commit(policy)
        s.store['direction'] = [1.]*12
        policy.clear()
        self.assertEqual(s.committed[0]['args']['vector'][0], -1.)
        self.assertEqual(s.evaluate(s.committed)['mean'], .9)
        self.assertTrue(all(set(x) == {'name','description','input_schema'} for x in s.tool_schemas()))

    def test_route_batches_and_atomic_budget(self):
        route = {'route': {'score': {'tool': 'probe.score', 'args': {'vector': [0.,1.]+[0.]*10}},
                          'threshold': .1, 'above': [{'tool': 'head.scale', 'args': {}}], 'below': []}}
        s = self.session(3)
        self.assertEqual(s.evaluate(route)['mean'], 1.)
        self.assertEqual(s.remaining, 0)
        s = self.session(2)
        with self.assertRaises(ame.BudgetExceeded):
            s.evaluate(route)
        self.assertEqual(s.remaining, 2)

    def test_illegal_controller_cannot_catch_and_continue(self):
        @ame.controller('test.illegal', '1-A')
        def bad(session):
            """Tries to hide a sealed-split violation."""
            try:
                session.evaluate([], 'confirm')
            except SealedSplitError:
                pass
            try:
                session.commit([])
            except RuntimeError:
                pass
        try:
            self.assertFalse(check_controller(bad).ok)
        finally:
            COMPONENTS.pop('test.illegal')


class ProblemRefereeTests(unittest.TestCase):
    def test_toy_problems(self):
        check_problem('toy.habit').assert_ok()
        check_problem('toy.clean').assert_ok()

    def test_all_controllers(self):
        for name in ('null', 'grid.steer', 'grid.route', 'replay', 'external'):
            with self.subTest(name=name):
                check_controller(name).assert_ok()

    def test_both_referees(self):
        for name in ('paired.three_number', 'paired.no_harm'):
            check_referee(name).assert_ok()

    def test_grouped_bootstrap_differs_from_row_bootstrap(self):
        a, b = [1.]*10+[0.]*10, [.5]*20
        grouped = paired_interval(a, b, ['a']*10+['b']*10)
        independent = paired_interval(a, b, list(range(20)))
        self.assertEqual(grouped, [-.5, .5])
        self.assertGreater(grouped[1]-grouped[0], independent[1]-independent[0])

    def test_mean_over_cases(self):
        self.assertEqual(mean_score([1.,0.,0.,0.], ['a','b','b','b'], 'mean_over_cases'), .5)
        self.assertEqual(mean_score([1.,0.,0.,0.]), .25)

    def test_protected_set_can_veto_benefit(self):
        arms = {name: ame.Arm([0.]*100) for name in ('unedited','placebo','best_prompt')}
        arms.update(edit=ame.Arm([1.]*100), protected_unedited=ame.Arm([1.]*100), protected_edit=ame.Arm([0.]*100))
        result = get('paired.no_harm').call(arms, list(range(100)))
        self.assertFalse(result['claim'])
        self.assertFalse(result['no_harm']['passed'])
