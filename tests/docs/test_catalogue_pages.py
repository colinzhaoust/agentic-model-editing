"""Built-in pages say what a row and a status mean, in words; next read catalogue.py and benchmark_records.py."""
import re
import unittest
from tests.framework_support import ROOT, cli


class OurNumbersTests(unittest.TestCase):
    def test_tool_rows_say_whether_the_committed_policy_holds_the_tool(self):
        page = (ROOT/'docs/builtins/steer.add_direction.md').read_text()
        self.assertIn('exercised this component, that is, called it at least once', page)
        header = next(line for line in page.splitlines() if line.startswith('model | problem |'))
        self.assertIn('| in the committed policy |', header)
        rows = [line.split(' | ') for line in page.splitlines() if line.startswith(('google/', 'unsloth/'))
                and 'controller and version' not in line and ' | 7 | ' in line]
        column = header.split(' | ').index('in the committed policy')
        marks = [row[column] for row in rows]
        self.assertEqual(marks.count('yes'), 1)           # grid.route's committed route steers; no other search's does
        for row in rows:
            self.assertEqual(row[column] == 'yes', 'steer.add_direction' in row[column - 1], row[:4])

    def test_controller_pages_have_no_committed_policy_column(self):
        page = (ROOT/'docs/builtins/grid.openings.md').read_text()
        self.assertIn('exercised this component', page)
        self.assertNotIn('in the committed policy |', page)

    def test_policy_cells_are_bounded_and_the_full_table_has_a_version_column(self):
        from agentic_model_editing.benchmark_records import POLICY_CELL
        table = (ROOT/'benchmarks/table.md').read_text().splitlines()
        header = table[2].split(' | ')
        self.assertEqual(header[-1], 'framework version')
        for line in table[4:]:
            cells = line.split(' | ')
            self.assertLessEqual(len(cells[header.index('committed policy')]), POLICY_CELL, cells[:4])
            self.assertTrue(cells[-1].startswith(('0.', 'not recorded (code ')), cells[-1])

    def test_policy_cell_keeps_short_policies_whole_and_summarises_long_routes(self):
        from agentic_model_editing.benchmark_records import policy_cell
        from agentic_model_editing.display import policy_summary
        short = [{'tool': 'head.scale', 'args': {'layer': 1, 'head': 0, 'factor': 0.0}}]
        self.assertEqual(policy_cell(short), policy_summary(short))
        leaf = [{'tool': 'reply.prefix', 'args': {'text': 'A long opening that goes on and on. ' * 4}}]
        route = {'route': {'score': {'tool': 'text.bow_score', 'args': {'vocabulary': ['w'] * 20, 'weights': [0.1] * 20}},
                           'threshold': 0.5, 'comparator': 'ge', 'missing': 'abstain', 'above': leaf,
                           'below': {'route': {'score': {'tool': 'probe.linear_score', 'args': {'layer': 3}},
                                               'threshold': 0.0, 'above': [], 'below': leaf}}}}
        cell = policy_cell(route, limit=200)
        self.assertTrue(cell.startswith('route: 2 tests (probe.linear_score, text.bow_score) → 3 leaves: '), cell)
        self.assertIn('abstain', cell)
        self.assertLessEqual(len(cell), 200)
        self.assertLessEqual(len(policy_cell(route, limit=40)), 40)

    def test_new_summaries_keep_the_framework_version(self):
        from agentic_model_editing.benchmark_records import framework_text, summary_record
        record = dict(model_name='m', benchmark={}, config={}, library_versions={'agentic-model-editing': '9.9.9'})
        self.assertEqual(summary_record(record)['framework_version'], '9.9.9')
        self.assertEqual(framework_text(summary_record(record)), '9.9.9')
        self.assertEqual(framework_text({'code_version': 'abcdef0123456789'}), 'not recorded (code abcdef012345)')


class StatusTests(unittest.TestCase):
    def status(self, name):
        catalogue = (ROOT/'docs/catalogue.md').read_text()
        return next(line for line in catalogue.splitlines() if f'| `{name}` |' in line).rsplit(' | ', 1)[1]

    def test_three_kinds_of_status(self):
        self.assertTrue(self.status('weights.remove_direction').startswith('run on a real model; record: [results/benchmarks/fixed-wsp_released'))
        self.assertTrue(self.status('fake').startswith('never run on a real model: '))
        self.assertEqual(self.status('exact_match'), 'no stored replay')
        self.assertTrue(self.status('grid.openings').startswith('run on a real model; record: [results/benchmarks/'))
        self.assertTrue(self.status('head.scale').startswith('its backend operation run on a real model by the doctor; record: '))
        self.assertIn('"never run on a real model" says why', (ROOT/'docs/catalogue.md').read_text())

    def test_a_record_takes_precedence_over_never(self):
        import json
        import tempfile
        from pathlib import Path
        from agentic_model_editing.catalogue import real_model_status
        from agentic_model_editing.registry import get
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ('replays', 'benchmarks', 'model_checks'):
                (root/'results'/folder).mkdir(parents=True)
            self.assertTrue(real_model_status(get('weights.remove_direction'), root).startswith('never run'))
            (root/'results/benchmarks/w.json').write_text(json.dumps(dict(
                benchmark=dict(evidence='local model'), components_exercised=['weights.remove_direction'])))
            self.assertEqual(real_model_status(get('weights.remove_direction'), root),
                             'run on a real model; record: [results/benchmarks/w.json](../results/benchmarks/w.json)')


class ParameterTableTests(unittest.TestCase):
    def test_defaults_and_bounds_are_words(self):
        from agentic_model_editing.catalogue import bounds_text, default_text
        self.assertEqual(default_text({}), 'required')
        self.assertEqual(default_text({'default': None}), 'none')
        self.assertEqual(default_text({'default': []}), 'empty list')
        self.assertEqual(default_text({'default': ''}), 'empty text')
        self.assertEqual(default_text({'default': 'mean'}), '`mean`')
        self.assertEqual(default_text({'default': [1.0, 4.0]}), '`[1.0, 4.0]`')
        self.assertEqual(bounds_text({'minimum': 0}), '>= 0')
        self.assertEqual(bounds_text({'minimum': -20, 'maximum': 20}), '-20 to 20')
        self.assertEqual(bounds_text({'enum': ['last']}), 'only `last`')
        self.assertEqual(bounds_text({}), '')
        for path in (ROOT/'docs/builtins').glob('*.md'):
            text = path.read_text()
            self.assertNotIn('"(required)"', text, path.name)
            self.assertNotRegex(text, r'\| \{("minimum"|"maximum"|"enum")?[^|]*\} \|', path.name)


class OpeningsExampleTests(unittest.TestCase):
    def test_the_grid_openings_example_commits_an_opening(self):
        page = (ROOT/'docs/builtins/grid.openings.md').read_text()
        example = page.split('## Use it', 1)[1].split('## Parameters', 1)[0]
        self.assertNotIn("get('toy.habit')", example)
        shown = re.search(r"openings it commits: \[(.+)\]", example)
        self.assertIsNotNone(shown, example)
        self.assertIn("'I keep my answer.'", shown.group(1))


class ListTests(unittest.TestCase):
    def test_ame_list_prints_one_sentence_per_component(self):
        from agentic_model_editing.display import first_sentence
        self.assertEqual(first_sentence('Do a thing. Then more. For example, x.'), 'Do a thing.')
        self.assertEqual(first_sentence('Scale by 0.5 here. Next.'), 'Scale by 0.5 here.')
        result = cli('list')
        self.assertEqual(result.returncode, 0, result.stderr)
        for line in result.stdout.splitlines():
            summary = re.split(r'\s+\d+-[A-Za-z0-9]+ ', line, 1)[1]
            self.assertTrue(summary.endswith('.'), line)
            self.assertNotRegex(summary[:-1], r'\. [A-Z]', line)


if __name__ == '__main__':
    unittest.main()
