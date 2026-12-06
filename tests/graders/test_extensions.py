"""Grader plugin and contribution checklist regressions; see docs/add-a-grader.md."""
import tempfile
import unittest
from pathlib import Path
from tests.framework_support import cli, ROOT


class GraderExtensionsTests(unittest.TestCase):
    def test_scaffold_and_checker(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = cli('new', 'grader', 'custom.grade', '--dir', tmp)
            self.assertEqual(result.returncode, 0, result.stderr)
            result = cli('check', str(Path(tmp)/'custom_grade.py'))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_six_guides_share_contribution_checklist(self):
        checklist = (ROOT/'CONTRIBUTING.md').read_text().split('Before proposing a change:\n\n')[1].split('\n\n')[0]
        shared = checklist.split('\n', 1)[1]
        index = (ROOT/'docs/index.md').read_text()
        names = dict(tool='my.tool', problem='my.problem', controller='my.search', referee='my.metric', backend='my.backend', grader='my.grader')
        for kind, name in names.items():
            path = ROOT/'docs'/('add-a-' + kind + '.md')
            self.assertTrue(path.exists(), str(path))
            text = path.read_text().rstrip()
            self.assertTrue(text.endswith(shared), kind)
            first = text[:-len(shared)].rstrip().splitlines()[-1]
            # Each guide's first item checks its own kind of component, not a tool.
            self.assertTrue(first.startswith(f'- Run `ame check {name} --plugin {name.replace(".", "_")}.py`'), first)
            self.assertIn(path.name, index)

    def test_reference_alias_inside_refusal_is_documented_limit(self):
        from agentic_model_editing import Item, Reply
        from agentic_model_editing.registry import get
        item = Item('synthetic', 'one', {'credited_aliases':['Amber'], 'not_assert':'Blue'}, 'Amber')
        self.assertEqual(get('answer_line_alias').call(item, Reply('Answer: Amber does not have a capital city.')), 1.0)
        self.assertEqual(get('answer_line_alias').call(item, Reply('Answer: Blue')), 0.0)
