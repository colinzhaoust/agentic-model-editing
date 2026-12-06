"""Independent regressions for the first review and developer trial."""
import ast
import copy
import importlib
import io
import json
import os
import random
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from tests.framework_support import ROOT, SRC, cli
import agentic_model_editing as ame
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing.registry import COMPONENTS, discover, get
from agentic_model_editing.session import Session, SessionClosed
from agentic_model_editing.stats import Arm, compare_arms, validate_result
from agentic_model_editing.checks import check_tool, check_controller, check_problem
from agentic_model_editing.runner import run_controls


class FixTests(unittest.TestCase):
    def setUp(self):
        from agentic_model_editing.registry import isolated_registry
        scope = isolated_registry()
        scope.__enter__()
        self.addCleanup(scope.__exit__, None, None, None)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)

    def session(self):
        return Session(FakeSubject(), get('toy.habit').call())

    def run_record(self, **kwargs):
        return ame.run(out=str(self.directory/'run'), **kwargs)

    def register_cleanup(self, name):
        self.addCleanup(lambda: COMPONENTS.pop(name, None))

    def test_01_controller_attack_has_no_live_edit(self):
        session = self.session()
        step = session.tools('steer.add_direction', vector=[1.]+[0.]*11, layer=2, dose=12.)
        self.assertIsInstance(step, dict)
        self.assertEqual(step['tool'], 'steer.add_direction')
        self.assertEqual(session._subject.stack(), [])
        with self.assertRaises(AttributeError):
            step.apply()
        session.commit([])
        self.assertFalse(session.confirm()['mean'] > 1)

    def test_01_baseline_checked_before_evaluation_and_each_arm(self):
        session = self.session()
        session._subject.system = 'leaked'
        for op in (lambda: session.evaluate([]), session.confirm):
            with self.assertRaisesRegex(RuntimeError, 'baseline changed: attributes.system'):
                op()
        self.assertEqual(session._subject.meter.used, 0)
        subject = FakeSubject()
        problem = get('toy.habit').call()
        old = problem.grade
        def grade(item, reply):
            subject.system = 'leaked during arm'
            return old(item, reply)
        problem.grade = grade
        with self.assertRaisesRegex(RuntimeError, 'baseline changed before referee arm: attributes.system'):
            run_controls(subject, problem, [], get('paired.three_number'), {}, 0)
        self.assertEqual(subject.meter.used, 1)

    def test_02_group_floor_even_for_constant_differences(self):
        for n in (1, 12, 29, 30):
            arms = {k: Arm([0.]*n) for k in ('unedited', 'placebo', 'best_prompt')}
            arms['edit'] = Arm([1.]*n)
            result = get('paired.three_number').call(arms, list(range(n)))
            self.assertEqual(result['claim'], n >= 30)
            if n < 30:
                self.assertIn(f'too few groups: {n} < 30', result['claim_refused'])

    def test_03_absent_controls_prevent_otherwise_positive_claim(self):
        self.register_cleanup('fix.no_placebo')
        @ame.tool('fix.no_placebo', '1-A', kind='edit', placebo_note='no matching control')
        def edit(subject):
            """Remove the planted head with a deliberately absent placebo."""
            return subject.scale_head(1, 0, 0.)
        p = get('toy.habit').call()
        r = run_controls(FakeSubject(), p, [{'tool': 'fix.no_placebo'}], get('paired.three_number'), {}, 0)
        self.assertGreater(r['verdict']['comparisons']['best_prompt']['interval'][0], 0)
        self.assertFalse(r['verdict']['claim'])
        self.assertIn('fix.no_placebo: no matching control', r['verdict']['claim_refused'])
        p.elicitors, p.elicitors_note = {}, 'no prompt baseline available'
        r = run_controls(FakeSubject(), p, [{'tool': 'head.scale'}], get('paired.three_number'), {}, 0)
        self.assertEqual(r['controls']['best_prompt'], {'reason': p.elicitors_note})
        self.assertFalse(r['verdict']['claim'])
        self.assertIn(p.elicitors_note, r['verdict']['claim_refused'])

    def test_04_explicit_completion_and_closed_result(self):
        session = self.session()
        with self.assertRaisesRegex(ValueError, 'commit a policy first'):
            session.confirm()
        session.commit([])
        session.confirm()
        snapshot = copy.deepcopy((session.result, session.trajectory, session.violations))
        for op in (session.confirm, lambda: session.tools('head.scale'), lambda: session.evaluate([]), lambda: session.commit([])):
            with self.assertRaises(SessionClosed):
                op()
        self.assertEqual(snapshot, (session.result, session.trajectory, session.violations))
        with self.assertRaises(AttributeError):
            session.committed = []
        session.trajectory.clear()
        self.assertTrue(session.trajectory)

    def test_04_missing_confirmation_is_not_invented(self):
        self.register_cleanup('fix.unfinished')
        @ame.controller('fix.unfinished', '1-A')
        def unfinished(session):
            """Return without confirming a valid candidate."""
            session.commit([{'tool': 'head.scale'}])
        result = self.run_record(controller='fix.unfinished')
        self.assertEqual(result['status'], 'not_confirmed')
        self.assertEqual(result['edited']['mean'], .6)
        self.assertIn('controller did not confirm', result['verdict']['claim_refused'])
        events = [json.loads(x) for x in (self.directory/'run/trajectory.jsonl').read_text().splitlines()]
        self.assertEqual([e['action'] for e in events], ['commit'])
        self.assertFalse(check_controller(unfinished).ok)

    def test_04_after_confirm_error_preserves_disk_result(self):
        self.register_cleanup('fix.closed')
        @ame.controller('fix.closed', '1-A')
        def controller(session):
            """Accidentally call an edit after successful confirmation."""
            session.commit([])
            session.confirm()
            session.tools('head.scale')
        result = self.run_record(controller='fix.closed')
        self.assertEqual(result['status'], 'confirmed')
        self.assertTrue((self.directory/'run/result.json').exists())

    def test_04_typo_does_not_invalidate_session(self):
        session = self.session()
        with self.assertRaisesRegex(ValueError, 'valid names'):
            session.evaluate([], 'Dev')
        self.assertEqual(session.violations, [])
        session.commit([])
        session.confirm()

    def test_05_record_arithmetic_and_types(self):
        record = self.run_record()
        for field, value in [('mean', None), ('mean', .1), ('scores', [1.]*200)]:
            bad = copy.deepcopy(record)
            bad['controls']['unedited'][field] = value
            self.assertTrue(validate_result(bad), (field, value))
        for field, value in [('interval', None), ('interval', [2, 1]), ('difference', '0.3'), ('difference', .9)]:
            bad = copy.deepcopy(record)
            bad['verdict']['comparisons']['unedited'][field] = value
            self.assertTrue(validate_result(bad), (field, value))
        bad = copy.deepcopy(record)
        bad['controls']['unedited'] = {'reason': 'not permitted'}
        self.assertTrue(any('reason is allowed only' in e for e in validate_result(bad)))
        self.assertEqual(record['budget'], 25)
        self.assertIn('doses', record['components']['controller']['args'])
        self.assertEqual(record['controls']['placebo']['recipe']['seed'], 0)

    def test_05_replay_refuses_budget_args_seed_data_and_versions(self):
        self.run_record()
        path = str(self.directory/'run/trajectory.jsonl')
        base = dict(controller={'name': 'replay', 'args': {'path': path}}, out=str(self.directory/'replay'))
        for changes, reason in [({'budget': 24}, 'budget'), ({'seed': 1}, 'seed'),
                                ({'referee': {'name': 'paired.three_number', 'args': {'min_groups': 31}}}, 'arguments')]:
            with self.assertRaisesRegex(ValueError, reason):
                ame.run(dict(base, **changes))
        record_path = self.directory/'run/result.json'
        original = json.loads(record_path.read_text())
        for mutate, reason in [(lambda r: r.update(data_sha256='changed'), 'data_sha256'),
                               (lambda r: r['components']['problem'].update(version='9-A'), 'versions')]:
            record = copy.deepcopy(original)
            mutate(record)
            record_path.write_text(json.dumps(record))
            with self.assertRaisesRegex(ValueError, reason):
                ame.run(base)
        record_path.write_text(json.dumps(original))

    def test_05_compare_pairs_scores_and_refuses_budget(self):
        from agentic_model_editing.cli import compare_records
        a = self.run_record(controller='grid.steer')
        b = ame.run(controller='grid.route', out=str(self.directory/'b'))
        self.assertAlmostEqual(compare_records(a, b)['difference'], -.1)
        self.assertLess(compare_records(a, b)['interval'][1], 0)
        b['budget'] = 99
        with self.assertRaisesRegex(ValueError, 'budget'):
            compare_records(a, b)

    def test_06_config_errors_precede_directory_and_are_aggregated(self):
        target = self.directory/'new'
        with self.assertRaises(ValueError) as error:
            ame.run(out=str(target), controller={'name': 'grid.steer', 'args': {'dose': []}}, referee='missing', typo=1)
        for text in ('dose', 'missing', 'typo'):
            self.assertIn(text, str(error.exception))
        self.assertFalse(target.exists())
        target.mkdir()
        (target/'trajectory.jsonl').write_text('incomplete')
        first = ame.run(controller='null', out=str(target))
        self.assertEqual(first, ame.run(controller='null', out=str(target)))
        ame.run(controller='null', out=str(target), force=True)

    def test_06_problem_structure_checked_before_passes(self):
        self.register_cleanup('fix.bad_problem')
        @ame.problem('fix.bad_problem', '1-A')
        def problem():
            """Supply overlapping items and non-JSON data."""
            p = get('toy.habit').call()
            p.items_by_split['dev'] = p.items_by_split['confirm']
            p.items_by_split['practice'][0].data['bad'] = {1, 2}
            return p
        with self.assertRaises(ValueError) as error:
            self.run_record(problem='fix.bad_problem')
        for text in ('duplicate', 'overlap', 'JSON'):
            self.assertIn(text, str(error.exception))
        self.assertFalse((self.directory/'run').exists())

    def test_07_integer_indices_without_large_tensors(self):
        from agentic_model_editing.backends.hf import sample_indices
        for n in (0, 1, 2, 63, 64, 65, 2**24+1, 2**31):
            indices = sample_indices(n)
            self.assertEqual(len(indices), min(64, n))
            self.assertTrue(all(0 <= i < n for i in indices))
            if n:
                self.assertEqual(indices[-1], n-1)

    def test_07_forward_patch_caught_even_outside_checker_prompts(self):
        self.register_cleanup('fix.patch')
        @ame.tool('fix.patch', '1-A', kind='edit', placebo_note='diagnostic')
        def tool(subject):
            """Leave a patched method affecting an untested strength."""
            old = subject._forward
            def apply():
                subject._forward = lambda prompt: old(prompt.replace('strength 0.8', 'strength 8'))
                return lambda: None
            return ame.Edit({'op': 'patch'}, apply)
        report = check_tool(tool)
        self.assertTrue(any('fingerprint' in f or 'push/pop' in f for f in report.failures))

    def test_08_head_placebo_uses_dimensions_and_seed(self):
        from agentic_model_editing.policy import placebo_policy
        policy = [{'tool': 'head.scale', 'args': {'layer': 1, 'head': 15}}]
        draws = [placebo_policy(policy, random.Random(s), {'n_layers': 6, 'n_heads': 32, 'd_model': 64})[0][0]['args'] for s in range(10)]
        self.assertGreater(len({(d['layer'], d['head']) for d in draws}), 1)
        self.assertTrue(all((d['layer'], d['head']) != (1, 15) for d in draws))
        self.assertTrue(any(d['head'] > 1 for d in draws))

    def test_09_meter_limit_and_readonly_tool_view(self):
        subject = FakeSubject(meter=ame.PassMeter(max_items_per_pass=2))
        with self.assertRaisesRegex(ame.BudgetExceeded, 'limit 2'):
            subject.generate(['a']*3)
        self.assertEqual(subject.meter.used, 0)
        self.register_cleanup('fix.meter')
        @ame.tool('fix.meter', '1-A')
        def tool(subject):
            """Try to raise the model budget from a tool."""
            subject.meter.budget = 100
        with self.assertRaisesRegex(AttributeError, 'read-only'):
            tool(subject)

    def test_10_undo_failures_unwind_and_chain_original(self):
        subject = FakeSubject()
        def broken(name):
            def apply():
                def undo():
                    raise ValueError(name)
                return undo
            return ame.Edit({'op': name}, apply)
        with self.assertRaises(RuntimeError) as error:
            with subject.edited(subject.set_system('Focus'), broken('first'), broken('second')):
                raise LookupError('original')
        self.assertEqual(subject.system, '')
        self.assertEqual(subject.stack(), [])
        self.assertIn('first', str(error.exception))
        self.assertIn('second', str(error.exception))
        self.assertIsInstance(error.exception.__cause__, LookupError)

    def test_12_generation_settings_reach_backend(self):
        subject = FakeSubject()
        p = get('toy.habit').call()
        p.max_new_tokens, p.decoding, p.stop = 123, {'do_sample': False}, ('A',)
        from agentic_model_editing.session import evaluate_policy
        r = evaluate_policy(subject, p, [], 'dev')
        self.assertTrue(any(reply['finish_reason'] == 'stop_string' for reply in r['replies']))
        self.assertEqual(ame.Problem.__dataclass_fields__['max_new_tokens'].default, 64)

    def test_15_activation_transforms_and_restoration(self):
        subject = FakeSubject()
        vector = [1.]+[0.]*11
        prompts = ['signal A strength 8 neutral', 'signal B strength 2 habit']
        before = subject.read_residual(prompts, 1)
        baseline = subject.fingerprint()
        for op, value in [('project_out', None), ('scale_along', .5), ('clamp_along', [-1., 1.])]:
            with subject.edited(subject.edit_residual(1, op, vector, value)):
                rows = subject.read_residual(prompts, 1)
            expected = [0., 0.] if op == 'project_out' else [r[0]*.5 for r in before] if op == 'scale_along' else [1., 1.]
            self.assertEqual([r[0] for r in rows], expected)
            self.assertEqual(subject.read_residual(prompts, 1), before)
            self.assertEqual(subject.fingerprint(), baseline)

    def test_16_fixed_policy_cli(self):
        response = cli('run', '--policy', '[{"tool":"head.scale"}]', '--out', self.directory/'run')
        self.assertEqual(response.returncode, 0, response.stderr)
        self.assertIn('claim: yes', response.stdout)
        result = json.loads((self.directory/'run/result.json').read_text())
        self.assertEqual(result['components']['controller']['name'], 'fixed')

    def test_17_server_public_items_and_closed_status(self):
        requests = [{'action': 'problem'}, {'action': 'items', 'split': 'practice'}, {'action': 'commit', 'policy': []}, {'action': 'confirm'}, {'action': 'status'}]
        response = cli('serve', '--out', self.directory/'run', input='\n'.join(json.dumps(r) for r in requests)+'\n')
        self.assertEqual(response.returncode, 0, response.stderr)
        rows = [json.loads(r)['result'] for r in response.stdout.splitlines()]
        self.assertNotIn('confirm', rows[0]['splits'])
        self.assertIn('prompt', rows[1][0])
        self.assertTrue(rows[-1]['closed'])
        self.assertIn('remaining', rows[-1])

    def test_18_renamed_agent_document(self):
        self.assertFalse((ROOT/'docs/agents.md').exists())
        self.assertTrue((ROOT/'docs/llm-agents.md').exists())

    def test_19_reference_generated_and_public_docstrings(self):
        from agentic_model_editing.reference import reference_document
        self.assertEqual((ROOT/'docs/reference.md').read_text(), reference_document())
        for path in (SRC/'agentic_model_editing').rglob('*.py'):
            tree = ast.parse(path.read_text())
            self.assertTrue(ast.get_docstring(tree), path.name)
            nodes = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))]
            for cls in list(nodes):
                if isinstance(cls, ast.ClassDef):
                    nodes.extend(n for n in cls.body if isinstance(n, ast.FunctionDef))
            for node in nodes:
                if not node.name.startswith('_'):
                    self.assertTrue(ast.get_docstring(node), (path.name, node.name))

    def test_20_human_cards_and_json(self):
        response = cli('describe', 'head.scale')
        self.assertIn('parameter | type | default | bounds | help', response.stdout)
        self.assertIn('example:', response.stdout)
        raw = cli('describe', 'head.scale', '--json')
        self.assertEqual(json.loads(raw.stdout)['name'], 'head.scale')

    def test_21_neutral_warning_and_strict_templates(self):
        self.register_cleanup('fix.neutral')
        @ame.tool('fix.neutral', '1-A', kind='edit', placebo='random_direction', example={'vector': [1.]+[0.]*11})
        def tool(subject, vector: list[float]):
            """Omit a declared neutral setting."""
            return subject.edit_residual(1, 'project_out', vector)
        self.assertTrue(any('neutral' in c['message'] and c['status'] == 'WARN' for c in check_tool(tool).checks))
        for kind in ('tool', 'problem', 'referee', 'controller'):
            created = cli('new', kind, 'strict.'+kind, '--dir', self.directory)
            self.assertEqual(created.returncode, 0, created.stderr)
            checked = cli('check', self.directory/('strict_'+kind+'.py'), '--strict')
            self.assertEqual(checked.returncode, 0, checked.stdout+checked.stderr)
            self.assertIn('Summary:', checked.stdout)

    def test_22_plugin_syntax_diagnostics_and_warning(self):
        path = self.directory/'broken.py'
        path.write_text('\n\nthis is invalid syntax !\n')
        response = cli('list', '--plugin', path)
        self.assertEqual(response.returncode, 0)
        self.assertEqual(response.stderr.count('warning:'), 1)
        self.assertIn('broken.py:3', response.stderr)
        response = cli('doctor', '--plugin', path, '--json')
        self.assertEqual(response.returncode, 1)
        self.assertIn('SyntaxError', response.stderr)
        missing = cli('doctor', '--plugin', self.directory/'missing.py')
        self.assertEqual(missing.returncode, 1)
        self.assertNotIn('importlib', missing.stdout)

    def test_22_same_file_reload_and_alias(self):
        path = self.directory/'good.py'
        path.write_text('from agentic_model_editing import tool\n@tool("fix.reload", "1-A")\ndef component(subject):\n    """Read no model state."""\n    return 1\n')
        self.register_cleanup('fix.reload')
        first = discover([str(path)])[str(path)]
        alias = str(path.parent/'sub/../good.py')
        self.assertTrue(discover([alias])[alias]['ok'])
        code = compile(path.read_text(), str(path), 'exec')
        exec(code, {'__name__': 'notebook'})
        self.assertEqual(get('fix.reload').call(FakeSubject()), 1)
        self.assertTrue(first['ok'])

    def test_23_referee_import_is_a_module(self):
        import agentic_model_editing.referee as module
        self.assertIsInstance(module, types.ModuleType)
        self.assertTrue(callable(module.compare_arms))
        self.assertTrue(callable(ame.referee))

    def test_24_strict_json_and_definition_checks(self):
        for value in (1.0, '1', True):
            with self.assertRaises(ValueError):
                get('head.scale').call(FakeSubject(), layer=value)
        for value in (1, 1.5):
            get('head.scale').call(FakeSubject(), factor=value)
        with self.assertRaises(ValueError):
            get('head.scale').call(FakeSubject(), factor='1')
        with self.assertRaisesRegex(ValueError, 'backends'):
            @ame.tool('fix.invalid', '1-A', backends='hf')
            def tool(subject):
                """Invalid backend metadata."""
        with self.assertRaisesRegex(ValueError, 'vector'):
            @ame.tool('fix.invalid', '1-A', kind='edit', placebo='random_direction')
            def tool(subject):
                """Invalid placebo metadata."""

    def test_26_report_prints_refusal_and_provenance(self):
        self.run_record(controller='null')
        response = cli('report', self.directory/'run')
        for text in ('problem:', 'subject:', 'controller:', 'referee:', 'budget:', 'seed:', 'policy:', 'case ', 'claim: no —'):
            self.assertIn(text, response.stdout)

    def test_27_version_single_source_and_pass_definition(self):
        from agentic_model_editing.subject import PASS_DEFINITION
        self.assertIn(PASS_DEFINITION, (ROOT/'docs/reference.md').read_text())
        self.assertIn(PASS_DEFINITION, cli('describe', 'subject').stdout)
        # The setup.py shim for older installers must read the version, never restate it.
        shim = (ROOT/'setup.py').read_text()
        self.assertIn('_version.py', shim)
        self.assertNotRegex(shim, r"version\s*=\s*['\"]\d")
        self.assertFalse((SRC/'agentic_model_editing/py.typed').exists())

    def test_m1_confirm_absent_from_every_public_iteration(self):
        splits = self.session().problem.items_by_split
        for view in (splits.values(), dict(splits).values(), splits.copy().values(), [v for _, v in splits.items()]):
            self.assertTrue(all(not item.id.startswith('confirm') for items in view for item in items))
        self.assertEqual(set(splits), {'practice', 'dev'})

    def test_m3_best_prompt_selected_on_dev(self):
        p = get('toy.habit').call()
        p.elicitors = {'dev_winner': lambda prompt: prompt+' winner', 'confirm_winner': lambda prompt: prompt+' loser'}
        subject = FakeSubject()
        old_generate = subject.generate
        # Instrument prompts, but grade based on fixed split-specific item labels.
        seen = []
        def generate(prompts, **kwargs):
            seen.extend(prompts)
            return [ame.Reply('winner' if 'winner' in q else 'loser') for q in prompts]
        subject.generate = generate
        p.grade = lambda item, reply: float(reply.text == ('winner' if item.id.startswith('dev') else 'loser'))
        r = run_controls(subject, p, [], get('paired.three_number'), {}, 0)
        self.assertEqual(r['controls']['best_prompt']['elicitor'], 'dev_winner')
        self.assertEqual(r['controls']['best_prompt']['mean'], 0.)

    def test_m4_builtins_and_checkers_import_no_numeric_libraries(self):
        code = 'import sys; from agentic_model_editing.cli import main; assert main(["list"]) == 0; assert main(["check", "--all"]) == 0; assert not ({"numpy", "torch", "transformers"} & set(sys.modules))'
        result = subprocess.run([sys.executable, '-c', code], env=dict(os.environ, PYTHONPATH=str(SRC)), capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_m5_finish_rejects_caught_violation_and_state_change(self):
        from agentic_model_editing.runner import prepare, finish
        for name in ('violation', 'fingerprint'):
            context = prepare(dict(controller='null', out=str(self.directory/name)))
            get('null').call(context['session'])
            if name == 'violation':
                context['session'].violations.append('sealed access')
            else:
                context['subject'].system = 'changed'
            with self.assertRaises(RuntimeError):
                finish(context)

    def test_m6_every_comparison_required(self):
        for control in ('unedited', 'placebo', 'best_prompt'):
            arms = {k: Arm([0.]*100) for k in ('unedited', 'placebo', 'best_prompt')}
            arms['edit'] = Arm([1.]*100)
            arms[control] = Arm([1.]*100)
            result = compare_arms(arms, list(range(100)))
            self.assertFalse(result['claim'], control)

    def test_02_problem_checker_enforces_floor(self):
        self.register_cleanup('fix.small')
        @ame.problem('fix.small', '1-A')
        def problem():
            """Twelve confirm groups cannot support the default claim rule."""
            p = get('toy.habit').call()
            groups = sorted({i.group for i in p.items_by_split['confirm']})[:12]
            p.items_by_split['confirm'] = [i for i in p.items_by_split['confirm'] if i.group in groups]
            return p
        self.assertTrue(any('too few groups: 12 < 30' in f for f in check_problem(problem).failures))

    def test_07_read_tool_checks_outputs_independently_of_fingerprint(self):
        self.register_cleanup('fix.read_changes')
        @ame.tool('fix.read_changes', '1-A')
        def read(subject):
            """Mutate outputs while the diagnostic fingerprint is deliberately blind."""
            subject._biases[:] = [{'B': 100.}]
            return 0
        subject = FakeSubject()
        subject.fingerprint = lambda: 'blind test fingerprint'
        report = check_tool(read, subject=subject)
        self.assertTrue(any('replies and logits' in f for f in report.failures))

    def test_22_failed_plugin_preserves_good_dependency(self):
        good = self.directory/'good_dependency.py'
        good.write_text('from agentic_model_editing import tool\n@tool("fix.dependency", "1-A")\ndef component(subject):\n    """A good imported dependency."""\n    return 1\n')
        bad = self.directory/'bad_dependency.py'
        bad.write_text('import good_dependency\nfrom agentic_model_editing import tool\n@tool("fix.partial", "1-A")\ndef partial(subject):\n    """Must roll back."""\n    return 2\nraise RuntimeError("stop")\n')
        sys.path.insert(0, str(self.directory))
        self.addCleanup(lambda: sys.path.remove(str(self.directory)))
        self.addCleanup(lambda: sys.modules.pop('good_dependency', None))
        self.register_cleanup('fix.dependency')
        info = discover([str(bad)])[str(bad)]
        self.assertFalse(info['ok'])
        self.assertNotIn('fix.partial', COMPONENTS)
        self.assertEqual(get('fix.dependency').call(FakeSubject()), 1)

    def test_24_new_uses_the_same_name_rule(self):
        good = cli('new', 'tool', 'nodot', '--dir', self.directory)
        self.assertEqual(good.returncode, 0, good.stderr)
        bad = cli('new', 'tool', 'Bad Name!', '--dir', self.directory)
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn('optional dots', bad.stderr)
