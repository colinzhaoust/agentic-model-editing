"""Runs write only where they are told, and a refused run leaves nothing; next read runner.py."""
import ast
from pathlib import Path
import tempfile
import unittest
from tests.framework_support import ROOT, cli


def runs_without_out(source):
    """Lines of run(...) calls on the package API that name no output folder."""
    lines = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Call):
            continue
        name = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, 'id', '')
        owner = node.func.value.id if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) else ''
        if name != 'run' or owner not in ('', 'ame'):
            continue
        # A positional config built by the test carries its own out, or is refused before any folder exists.
        if not node.args and not any(k.arg in ('out', None) for k in node.keywords):
            lines.append(node.lineno)
    return lines


class RunFolderTests(unittest.TestCase):
    def test_no_test_runs_into_the_default_folder(self):
        self.assertEqual(runs_without_out("import agentic_model_editing as ame\name.run(controller='null')\n"), [2])
        self.assertEqual(runs_without_out("run(controller='null', out=tmp)\nsubprocess.run(['x'])\n"), [])
        for path in sorted((ROOT/'tests').rglob('*.py')):
            self.assertEqual(runs_without_out(path.read_text()), [], f'{path.name}: pass out= a temporary folder')

    def test_run_refused_before_any_pass_leaves_no_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = cli('run', '--controller', 'grid.rout', '--out', Path(tmp)/'run')    # a name that does not exist
            self.assertEqual(result.returncode, 1)
            self.assertFalse((Path(tmp)/'run').exists())
            result = cli('run', '--controller', 'grid.rout', cwd=tmp)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(list(Path(tmp).iterdir()), [])               # not even an empty ame-runs/

    def test_run_refused_after_a_pass_keeps_its_journals_and_says_so(self):
        bad = '[{"tool":"steer.add_direction","args":{"vector":[1,0]}}]'     # passes the schema, fails when applied
        with tempfile.TemporaryDirectory() as tmp:
            result = cli('run', '--policy', bad, '--out', Path(tmp)/'run')
            self.assertEqual(result.returncode, 1)
            self.assertIn('vector must have 12 finite numbers', result.stderr)
            # The unedited arm was already measured: on a real model that is work a rerun resumes from.
            self.assertTrue(any((Path(tmp)/'run').iterdir()))
            self.assertIn('the partial run is kept in', result.stderr)
            self.assertIn('--force starts over', result.stderr)

    def test_refusal_keeps_a_folder_that_already_held_a_run(self):
        from agentic_model_editing import run
        with tempfile.TemporaryDirectory() as tmp:
            run(controller='null', out=tmp, limit=2)
            before = sorted(p.name for p in Path(tmp).iterdir())
            with self.assertRaisesRegex(ValueError, 'resume mismatch'):
                run(controller='null', out=tmp, limit=2, seed=5)
            self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), before)
            empty = Path(tmp)/'empty'
            empty.mkdir()
            with self.assertRaises(ValueError):
                run(controller='no.such.controller', out=str(empty))
            self.assertEqual(list(empty.iterdir()), [])                   # the folder the user made stays, empty
