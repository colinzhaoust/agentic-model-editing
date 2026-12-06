"""Round-four display, generated evidence and ownership handoff checks; next read FIX4_NOTES.md."""
import copy
import io
import json
import math
from pathlib import Path
import re
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from tests.framework_support import ROOT, cli
from agentic_model_editing import run
from agentic_model_editing.display import canonical, human, number, policy_summary, state_digest
from agentic_model_editing.cli import table, dump, show_config
from agentic_model_editing.records import require_portable


def perturb(value, direction):
    """Move every float in the fixture exactly one representable value."""
    if isinstance(value, float):
        return math.nextafter(value, direction)
    if isinstance(value, dict):
        return {k: perturb(v, direction) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [perturb(v, direction) for v in value]
    return value


class DisplayTests(unittest.TestCase):
    def test_one_ulp_preserves_human_output_and_shown_state_digest(self):
        from agentic_model_editing.backends.fake import FakeSubject
        from agentic_model_editing.controllers import direction
        from agentic_model_editing import Session
        from agentic_model_editing.registry import get
        subject = FakeSubject()
        vector = direction(Session(subject, get('toy.habit').call()), layer=1)
        with subject.edited(get('steer.add_direction').call(subject, vector=vector, layer=1, dose=4.)):
            state = subject._fingerprint_state()['attributes']
        fixture = dict(state=state, scores={'edit': .8135461760461761, 'unedited': .6028860028860028},
                       policy=[dict(tool='steer.add_direction', args=dict(vector=vector, dose=4., layer=1))])
        for direction_value in (math.inf, -math.inf):
            changed = perturb(fixture, direction_value)
            self.assertNotEqual(fixture, changed)
            self.assertEqual(state_digest(fixture), state_digest(changed))
            self.assertEqual(human(fixture, vectors=True), human(changed, vectors=True))
            self.assertEqual(policy_summary(fixture['policy']), policy_summary(changed['policy']))
            for score in fixture['scores']:
                self.assertEqual(number(fixture['scores'][score]), number(changed['scores'][score]))
        self.assertEqual(canonical({'x': 1.234567890123}), {'x': 1.23456789})
        self.assertEqual(human([1.234567]*12, vectors=True), '[1.235, 1.235, 1.235, 1.235, …]')
        self.assertIn('vector[12]', policy_summary(fixture['policy']))
        # The exact restoration check must still notice a one-ULP weight mutation.
        baseline = subject.fingerprint()
        subject.weights[0][0] = math.nextafter(subject.weights[0][0], math.inf)
        self.assertNotEqual(subject.fingerprint(), baseline)
        exact = io.StringIO()
        with redirect_stdout(exact):
            dump(fixture)
        self.assertEqual(json.loads(exact.getvalue()), fixture)

        # Raw integrity hashes must not leak through the human doctor output.
        from agentic_model_editing.cli import main
        for status in ('PASS', 'FAIL'):
            output = io.StringIO()
            checks = [dict(name='generate fingerprint', status=status, value='exact-integrity-hash')]
            with patch.dict('agentic_model_editing.registry.DISCOVERY', {}, clear=True), \
                 patch('agentic_model_editing.doctor.doctor', return_value=checks), redirect_stdout(output):
                self.assertEqual(main(['doctor', '--model', 'public/model']), int(status == 'FAIL'))
            self.assertNotIn('exact-integrity-hash', output.getvalue())
            self.assertIn('unchanged' if status == 'PASS' else 'changed', output.getvalue())

    def test_table_config_and_json_precision(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'run'
            record = run(controller='grid.route', out=str(out))
            original = table(record)
            for direction in (math.inf, -math.inf):
                self.assertEqual(original, table(perturb(record, direction)))
            for command in ('run', 'report'):
                args = ['run', '--controller', 'grid.route', '--out', out] if command == 'run' else ['report', out]
                result = cli(*args)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(result.stdout.startswith('arm          score'))
                self.assertIn('Resolved config stored in:', result.stdout)
                self.assertNotIn('Resolved config:\n', result.stdout)
                self.assertIn('vector[12]', result.stdout)
                expanded = cli(*args, '--show-config')
                self.assertEqual(expanded.returncode, 0, expanded.stderr)
                self.assertIn('Resolved config:\n', expanded.stdout)
                self.assertLess(expanded.stdout.index('arm          score'), expanded.stdout.index('Resolved config:'))
                machine = cli(*args, '--json')
                self.assertEqual(json.loads(machine.stdout)['policy'], record['policy'])
                self.assertEqual(original.splitlines()[5:7], result.stdout.splitlines()[5:7])
            for case_line in original.splitlines()[5:7]:
                self.assertLess(case_line.index('unedited='), case_line.index('edit='))
                self.assertLess(case_line.index('edit='), case_line.index('placebo='))
                self.assertLess(case_line.index('placebo='), case_line.index('best_prompt='))

    def test_every_command_stdout_is_path_free(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            run(controller='null', out=str(tmp/'run'), limit=2)
            responses = '{"action":"commit","policy":[]}\n{"action":"confirm"}\n'
            replies = tmp/'replies.jsonl'
            from agentic_model_editing.registry import get
            problem = get('toy.habit').call()
            replies.write_text(''.join(json.dumps(dict(id=i.id, reply=i.gold))+'\n' for i in problem.items_by_split['confirm']))
            commands = [('quickstart',), ('list',), ('list', '--json'), ('describe', 'steer.add_direction'),
                        ('describe', 'steer.add_direction', '--json'), ('new', 'tool', 'local.fixture', '--dir', tmp/'plugin'),
                        ('check', 'exact_match'), ('run', '--controller', 'null', '--limit', '2', '--out', tmp/'run'),
                        ('report', tmp/'run'), ('report', tmp/'run', '--show-config'), ('report', tmp/'run', '--json'),
                        ('schema', 'tools'), ('doctor',), ('doctor', '--json'),
                        ('score', replies, '--problem', 'toy.habit'), ('score', replies, '--problem', 'toy.habit', '--json'),
                        ('serve', '--out', tmp/'serve')]
            for command in commands:
                with self.subTest(command=command[0]):
                    result = cli(*command, input=responses if command[0] == 'serve' else None)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertNotRegex(result.stdout, r"(?:^|[\s\"'=:(])/(?!/)[^\s\"]+")
                    self.assertNotIn(str(ROOT), result.stdout)
            described = cli('describe', 'steer.add_direction').stdout
            self.assertRegex(described, r'defined at: agentic_model_editing/tools/__init__\.py:\d+')


class GeneratedEvidenceTests(unittest.TestCase):
    def test_generated_sections_use_records_and_exact_size(self):
        from scripts.generate_upkeep import documents, core_size, measured
        from scripts.generate_models import render
        for name, text in documents().items():
            self.assertEqual((ROOT/name).read_text(), text, name)
        measured_size = int(re.search(r'Core size: (\d+) lines', (ROOT/'docs/testing.md').read_text()).group(1))
        self.assertEqual(measured_size, core_size())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'replays').mkdir()
            record = json.loads(next((ROOT/'results/replays').glob('*.json')).read_text())
            (root/'replays/observation.json').write_text(json.dumps(record))
            first = measured(root)
            record['arms']['unedited']['framework_score'] = .123456789
            (root/'replays/observation.json').write_text(json.dumps(record))
            self.assertNotEqual(first, measured(root))
            self.assertIn('0.123', measured(root))
            self.assertIn('0 doctor checks and 1 stored-run replays', measured(root))
        for name in ('docs/real-models.md', 'examples/replay_stored_run/README.md', 'results/LAYOUT.md'):
            self.assertNotIn('not included in the brief', (ROOT/name).read_text())
            self.assertNotIn('only the tiny GPT-2 fixture has been exercised', (ROOT/name).read_text())

    def test_opening_example_is_measured_and_regenerates(self):
        from examples.opening_case.generate import documents
        generated = documents()
        for name, text in generated.items():
            self.assertEqual((ROOT/'examples/opening_case'/name).read_text(), text)
        inputs, output = (json.loads(generated[name]) for name in ('input.json', 'output.json'))
        self.assertEqual(inputs['item']['id'], output['item_id'])
        self.assertNotEqual(output['unedited']['reply'], inputs['item']['gold'])
        self.assertEqual(output['edited']['reply'], inputs['item']['gold'])
        self.assertEqual(output['referee']['n_items'], 200)
        self.assertEqual(set(output['referee']['comparisons']), {'unedited', 'placebo', 'best_prompt'})
        self.assertEqual(output['referee']['scores']['edit'], '1.000')
        self.assertTrue(output['referee']['claim'])

    def test_index_links_and_style_palette_and_regeneration(self):
        index = (ROOT/'docs/index.md').read_text()
        for link in re.findall(r'\]\(([^)#]+)', index):
            self.assertTrue((ROOT/'docs'/link).is_file(), link)
        for name in ('quickstart', 'tour', 'concepts', 'add-a-tool', 'add-a-problem', 'add-a-referee', 'add-a-controller',
                     'real-models', 'llm-agents', 'catalogue', 'reference', 'results', 'testing', 'troubleshooting'):
            self.assertIn(name+'.md', index)
        style = (ROOT/'docs/style.md').read_text()
        palette = (ROOT/'assets/palette.py').read_text()
        for name, value in re.findall(r"(\w+) = '(#[\da-f]+)'", palette):
            self.assertIn(name, style)
            self.assertIn(value, style)
        for path in ('assets/make_sketches.py', 'analysis/make_figures.py', 'related_work/render_map.py', 'examples/opening_case/generate.py'):
            self.assertIn(path, style)
            self.assertTrue((ROOT/path).is_file())
        for phrase in ('3 decimals', '4 significant digits', '10 significant digits', 'never carry measured numbers', 'never hand-drawn', 'alt text'):
            self.assertIn(phrase, style)

    def test_make_check_uses_temporary_bytecode_and_install_tier(self):
        text = (ROOT/'Makefile').read_text()
        self.assertIn('export PYTHONDONTWRITEBYTECODE := 1', text)
        self.assertIn('PYTHONPYCACHEPREFIX="$$cache"', text)
        self.assertIn('mktemp -d', text)
        self.assertIn('check-install:', text)
        from tests.cli.test_framework_packaging import PackagingTests
        import os
        if os.environ.get('AME_TEST_TIER') != 'install':
            self.assertTrue(PackagingTests.__unittest_skip__)

    def test_glossary_handoff_covers_front_page_terms_without_editing_space(self):
        from scripts.glossary_gaps import gaps
        missing = gaps()
        # The glossary gained these entries after round 4; the audit must now find them present.
        self.assertNotIn('credit', {row['term'] for row in missing})
        self.assertNotIn('chat template', {row['term'] for row in missing})
        for row in missing:
            self.assertTrue(row['definition'])
            self.assertTrue((ROOT/row['link']).is_file(), row['term'])
            self.assertNotIn('### '+row['term']+'\n', (ROOT/'space/glossary.md').read_text())

    def test_replay_scripts_round_human_output_and_keep_json_exact(self):
        from tests.examples.test_replay import ReplayTests
        from tests.examples.stored_fixture import stored_run
        import subprocess
        import sys
        import os
        from tests.framework_support import SRC
        with tempfile.TemporaryDirectory() as directory:
            result, report = ReplayTests().invoke(Path(directory)/'replay')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('"framework_score": 0.750', result.stdout)
            self.assertEqual(json.loads(result.stdout)['arms']['frozen']['framework_score'], .75)
            for script in ('replay.py', 'grader_parity.py'):
                root = Path(directory)/script
                stored_run(root, True)
                command = [sys.executable, str(ROOT/'examples/replay_stored_run'/script),
                           '--items', str(root/'items.jsonl'), '--replies', str(root/'replies_confirmation.jsonl')]
                if script == 'replay.py':
                    command += ['--policy', str(root/'policy.json'), '--model', 'fake', '--out', str(root/'out')]
                result = subprocess.run(command+['--json'], capture_output=True, text=True,
                                        env=dict(os.environ, PYTHONPATH=str(SRC)))
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIsInstance(json.loads(result.stdout), dict)

    def test_backend_measurements_are_not_labelled_unmeasured(self):
        from agentic_model_editing.catalogue import doctor_numbers
        text = doctor_numbers('head.scale')
        self.assertIn('head effect: PASS', text)
        self.assertIn('head restoration: PASS', text)
        self.assertIn('not an isolated score gain', text)
        self.assertEqual(doctor_numbers('grid.route'), '')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            row = dict(model_name='public/test', model_revision='abc',
                       checks=[dict(name='head effect', status='FAIL', value=False)])
            (root/'check.json').write_text(json.dumps(row))
            self.assertIn('head effect: FAIL', doctor_numbers('head.scale', root))
