"""scripts/check.py starts each stage itself and matches the Makefile; next read docs/testing.md."""
import contextlib
import io
import re
import sys
import unittest
from types import SimpleNamespace
from tests.framework_support import ROOT


def makefile_commands():
    """The Python command lines of each Makefile target, without their environment prefixes."""
    targets, name = {}, None
    for line in (ROOT/'Makefile').read_text().splitlines():
        header = re.match(r'([a-z-]+):', line)
        if header:
            name = header.group(1)
        found = re.search(r'\$\(PYTHON\) (.+)$', line) if line.startswith('\t') else None
        if found and name:
            targets.setdefault(name, []).append(found.group(1))
    return targets


class CheckScriptTests(unittest.TestCase):
    def test_stages_run_directly_and_equal_the_makefile_targets(self):
        from scripts.check import STAGES, main
        targets = makefile_commands()
        for name, commands in STAGES.items():
            self.assertEqual(commands, targets[name], name)
        calls = []
        def run(command, env, cwd):
            calls.append((command, env, cwd))
            return SimpleNamespace(returncode=0)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main(run), 0)
        self.assertEqual(len(calls), sum(map(len, STAGES.values())))
        for command, env, cwd in calls:
            self.assertEqual(command[0], sys.executable)          # was: make TARGET, which may not start
            self.assertNotIn('make', command)
            self.assertEqual(cwd, ROOT)
            self.assertIn(str(ROOT/'src'), env['PYTHONPATH'])
            self.assertEqual(env['PYTHONDONTWRITEBYTECODE'], '1')
        self.assertEqual(out.getvalue().count('SUMMARY'), 5)

    def test_a_failed_or_unstartable_stage_is_reported_with_its_reason(self):
        from scripts.check import main
        def run(command, env, cwd):
            if 'compileall' in command:
                raise OSError('cannot start')
            return SimpleNamespace(returncode=int('lint.py' in command[-1]))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main(run), 1)
        text = out.getvalue()
        self.assertEqual(text.count('could not start'), 1)
        self.assertIn('cannot start', text)
        self.assertIn('SUMMARY compile: FAIL', text)
        self.assertIn('SUMMARY cpu-test: PASS', text)
        self.assertIn('SUMMARY research-check: FAIL', text)
