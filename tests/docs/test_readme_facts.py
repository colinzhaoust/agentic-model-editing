"""README facts that drift: section 5 numbers, the package tree, the tour link; next read benchmarks/table.md."""
import re
import unittest
from tests.framework_support import ROOT

MODELS = {'Llama-3.2-3B-Instruct': 'unsloth/Llama-3.2-3B-Instruct', 'gemma-4-E2B-it': 'google/gemma-4-E2B-it'}


def readme_rows():
    """The rows of the table in README section 5, as lists of cells."""
    section = (ROOT/'README.md').read_text().split('## 5. ', 1)[1].split('\n## ', 1)[0]
    lines = [line for line in section.splitlines() if line.startswith('| ') and not line.startswith('| Model')]
    return [[cell.strip() for cell in line.strip('|').split('|')] for line in lines if not set(line) <= set('|- ')]


def table_row(model):
    """The generated row of grid.openings on the shipped problem for one model, by column heading."""
    lines = (ROOT/'benchmarks/table.md').read_text().splitlines()
    header = lines[2].split(' | ')
    for line in lines[4:]:
        cells = line.split(' | ')
        if cells[0] == model and cells[1] == 'pushback.entityquestions' and cells[2].startswith('grid.openings '):
            return dict(zip(header, cells))
    raise AssertionError('no grid.openings row for ' + model)


def points(text):
    """'+0.046 [+0.017, +0.076]' -> '+4.6 points [+1.7, +7.6]', with the README's minus sign."""
    values = [float(v) for v in re.findall(r'[-+]\d+\.\d+', text)]
    signed = ['{:+.1f}'.format(v * 100).replace('-', '−') for v in values]
    return f'{signed[0]} points [{signed[1]}, {signed[2]}]'


class ReadmeSectionFiveTests(unittest.TestCase):
    def test_every_number_matches_the_generated_table(self):
        rows = readme_rows()
        self.assertEqual(len(rows), 2)
        for model, n, unedited, prompt, edit, gain, claim in rows:
            row = table_row(MODELS[model])
            self.assertEqual(row['edit'], f'{edit} (n={n})', model)
            self.assertEqual(row['unedited'], f'{unedited} (n={n})', model)
            self.assertEqual(row['best prompt'], f'{prompt} (n={n})', model)
            self.assertEqual(points(row['edit − best prompt [95% interval]']), gain, model)
            self.assertEqual(row['claim and reasons'].split(':')[0], claim.split(':')[0], model)

    def test_points_conversion(self):
        self.assertEqual(points('+0.052 [-0.001, +0.103]'), '+5.2 points [−0.1, +10.3]')


class ReadmeLayoutTests(unittest.TestCase):
    def test_how_it_is_built_names_every_subpackage(self):
        tree = (ROOT/'README.md').read_text().split('## How it is built', 1)[1].split('```', 2)[1]
        package = ROOT/'src/agentic_model_editing'
        for folder in sorted(p for p in package.iterdir() if (p/'__init__.py').exists()):
            self.assertIn('  ' + folder.name + '/', tree, folder.name)

    def test_the_commands_that_print_show_their_output_and_are_run(self):
        from tests.docs.test_readme import blocks
        found = blocks((ROOT/'README.md').read_text())
        for needle in ('ame run --plugin', 'ame agent replay run-scripted', 'ame session confirm', 'compare_runs.py'):
            block = next(b for b in found if needle in b['code'] and not b['skip'])
            self.assertIsNotNone(block['expected'], needle)
            self.assertGreaterEqual(len([l for l in block['expected'].splitlines() if l != '…']), 2, needle)

    def test_the_tour_is_linked_from_the_first_screen(self):
        first_screen = (ROOT/'README.md').read_text().split('## 1. ', 1)[0]
        self.assertIn('](docs/tour.md)', first_screen)


if __name__ == '__main__':
    unittest.main()
