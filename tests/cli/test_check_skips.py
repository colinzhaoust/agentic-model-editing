"""scripts/check.py passes without the figure libraries and says what it did not run; next read docs/testing.md."""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from tests.framework_support import ROOT

MAP = 'related_work/render_map.py'


def check(run):
    """Exit code and printed text of scripts/check.py with its commands replaced by `run`."""
    from scripts.check import main
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main(run)
    return code, out.getvalue()


class RedrawSkipTests(unittest.TestCase):
    def test_a_map_that_cannot_be_drawn_or_compared_is_a_skip_not_a_failure(self):
        for code, reason in ((4, 'not drawn: matplotlib and Pillow are not installed'), (3, 'not comparable')):
            status, text = check(lambda command, env, cwd: SimpleNamespace(returncode=code if MAP in command[1] else 0))
            self.assertEqual(status, 0, text)
            self.assertIn(f'SKIP {MAP} --check: {reason}', text)
            self.assertIn(f'(exit {code})', text)
            self.assertIn('SUMMARY research-check: PASS (1 check skipped)', text)
            self.assertIn('Not run, and why:', text)
            self.assertEqual(text.count(f'SKIP {MAP}'), 2)        # where it happened, and again at the end

    def test_a_stale_map_and_the_same_codes_from_another_command_still_fail(self):
        status, text = check(lambda command, env, cwd: SimpleNamespace(returncode=int(MAP in command[1])))
        self.assertEqual(status, 1)
        self.assertIn('SUMMARY research-check: FAIL', text)
        for code in (3, 4):
            status, text = check(lambda command, env, cwd: SimpleNamespace(returncode=code if 'lint.py' in command[1] else 0))
            self.assertEqual(status, 1, code)
            self.assertNotIn('SKIP', text)

    def test_the_map_script_itself_exits_4_without_the_libraries(self):
        """The real script, with matplotlib and PIL replaced by modules that cannot be imported."""
        with tempfile.TemporaryDirectory() as tmp:
            for name in ('matplotlib', 'PIL'):
                (Path(tmp)/name).mkdir()
                (Path(tmp)/name/'__init__.py').write_text("raise ImportError('shadowed for a test')\n")
            env = dict(os.environ, PYTHONPATH=tmp, PYTHONDONTWRITEBYTECODE='1')
            result = subprocess.run([sys.executable, str(ROOT/MAP), '--check'], env=env, cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 4, result.stdout + result.stderr)
        self.assertIn('NOT DRAWN', result.stderr)

    def test_the_other_redraw_scripts_exit_4_too(self):
        """The overview, the figures and the sketches: the same exit code, so a caller can tell 'not drawn'."""
        with tempfile.TemporaryDirectory() as tmp:
            for name in ('matplotlib', 'PIL'):
                (Path(tmp)/name).mkdir()
                (Path(tmp)/name/'__init__.py').write_text("raise ImportError('shadowed for a test')\n")
            env = dict(os.environ, PYTHONPATH=tmp, PYTHONDONTWRITEBYTECODE='1')
            for script in ('assets/make_overview.py', 'analysis/make_figures.py', 'assets/make_sketches.py'):
                result = subprocess.run([sys.executable, str(ROOT/script), '--check'], env=env, cwd=ROOT,
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 4, script + result.stdout + result.stderr)
                self.assertIn('NOT DRAWN', result.stderr, script)

    def test_check_exit_tells_stale_from_not_comparable(self):
        sys.path.insert(0, str(ROOT/'assets'))
        try:
            import figure_pins
        finally:
            sys.path.remove(str(ROOT/'assets'))
        libraries, _ = figure_pins.pinned()
        original = figure_pins.installed
        try:
            with contextlib.redirect_stderr(io.StringIO()) as err:
                figure_pins.installed = lambda name: libraries[name]            # the pinned versions
                self.assertEqual(figure_pins.check_exit([], 'redraw'), 0)
                self.assertEqual(figure_pins.check_exit(['a.png'], 'redraw'), 1)
                figure_pins.installed = lambda name: '0.0.0'                     # other versions
                self.assertEqual(figure_pins.check_exit(['a.png'], 'redraw'), figure_pins.NOT_COMPARABLE)
        finally:
            figure_pins.installed = original
        self.assertIn('STALE: a.png; run redraw', err.getvalue())
        self.assertIn('NOT COMPARABLE', err.getvalue())

    def test_the_pages_say_which_checks_need_the_figure_libraries(self):
        for name in ('CONTRIBUTING.md', 'docs/testing.md'):
            text = (ROOT/name).read_text()
            for needed in ('assets/REQUIREMENTS-figures.txt', 'related_work/render_map.py --check',
                           'assets/make_sketches.py --check', 'analysis/make_figures.py --check', 'SKIP'):
                self.assertIn(needed, text, name)
        workflow = (ROOT/'.github/workflows/ci.yml').read_text()
        self.assertIn('assets/REQUIREMENTS-figures.txt', workflow)
        self.assertIn('related_work/render_map.py --check', workflow)


class SkippedTestReportTests(unittest.TestCase):
    def test_reasons_are_counted_per_stage_and_printed_at_the_end(self):
        def run(command, env, cwd):
            if 'unittest' in command:
                with open(env['AME_SKIP_REPORT'], 'a') as stream:
                    stream.write(''.join(json.dumps(reason) + '\n' for reason in ('needs torch', 'needs torch', 'needs a model')))
            return SimpleNamespace(returncode=0)
        status, text = check(run)
        self.assertEqual(status, 0)
        end = text.split('Not run, and why:\n', 1)[1]
        self.assertEqual(end.splitlines(), ['SKIPPED TESTS cpu-test: 3', '    2  needs torch', '    1  needs a model'])

    def test_nothing_skipped_prints_no_block(self):
        status, text = check(lambda command, env, cwd: SimpleNamespace(returncode=0))
        self.assertEqual(status, 0)
        self.assertNotIn('Not run', text)
        self.assertNotIn('SKIP', text)

    def test_a_skipped_test_writes_its_reason_only_when_asked(self):
        code = ("import unittest, tests\n"
                "class T(unittest.TestCase):\n"
                "    @unittest.skip('no model here')\n"
                "    def test_a(self): pass\n"
                "    def test_b(self): self.skipTest('no GPU here')\n"
                "    def test_c(self): pass\n"
                "result = unittest.TextTestRunner(stream=open(__import__('os').devnull, 'w')).run(unittest.defaultTestLoader.loadTestsFromTestCase(T))\n"
                "assert len(result.skipped) == 2 and result.wasSuccessful()\n")
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp)/'skipped.jsonl'
            base = {k: v for k, v in os.environ.items() if k != 'AME_SKIP_REPORT'}
            env = dict(base, PYTHONPATH=os.pathsep.join([str(ROOT/'src'), str(ROOT)]), PYTHONDONTWRITEBYTECODE='1')
            for variables, expected in ((env, None), (dict(env, AME_SKIP_REPORT=str(report)), ['no model here', 'no GPU here'])):
                result = subprocess.run([sys.executable, '-c', code], env=variables, cwd=tmp, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                found = [json.loads(line) for line in report.read_text().splitlines()] if report.exists() else None
                self.assertEqual(found, expected)
