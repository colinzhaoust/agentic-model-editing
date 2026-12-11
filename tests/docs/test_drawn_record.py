"""A stale image is found without drawing it: the record of the last draw; next read assets/drawn_record.py."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from tests.framework_support import ROOT

sys.path.insert(0, str(ROOT/'assets'))
try:
    import drawn_record  # noqa: E402
    import figure_pins  # noqa: E402
finally:
    sys.path.remove(str(ROOT/'assets'))

HERE, THERE = 'Darwin x86_64, FreeType 2.11.0 (system)', 'Linux x86_64, FreeType 2.6.1 (local)'


def tree(root):
    """A small repository with one data file, one script and one image, and its record."""
    for name, text in (('data.json', '{"n": 1}'), ('draw.py', '# draws\n'), ('assets/a.png', 'pixels')):
        (root/name).parent.mkdir(parents=True, exist_ok=True)
        (root/name).write_text(text)
    drawn_record.write('figures', [root/'data.json', root/'draw.py'], [root/'assets/a.png'], HERE, root=root)


class CommittedRecordTests(unittest.TestCase):
    def test_every_recorded_input_and_image_has_its_recorded_hash(self):
        for kind in drawn_record.KINDS:
            self.assertEqual(drawn_record.problems(kind), [], kind)

    def test_every_committed_image_is_in_the_record(self):
        recorded = {name for entry in drawn_record.read().values() for name in entry['outputs']}
        images = [ROOT/'assets'/'overview.png']
        for folder, patterns in (('figures', ('*.png', '*.svg')), ('assets/map', ('*.png', '*.svg')),
                                 ('assets/sketches', ('*.png',))):
            images += [path for pattern in patterns for path in sorted((ROOT/folder).glob(pattern))]
        self.assertGreater(len(images), 50)
        self.assertEqual([p.relative_to(ROOT).as_posix() for p in images
                          if p.relative_to(ROOT).as_posix() not in recorded], [])

    def test_the_command_is_part_of_make_check_and_the_figures_job_may_not_fail_quietly(self):
        from scripts.check import STAGES
        self.assertIn('assets/drawn_record.py --check', STAGES['docs-check'])
        workflow = (ROOT/'.github/workflows/ci.yml').read_text()
        self.assertNotIn('continue-on-error', workflow)
        self.assertIn('assets/drawn_record.py --check', (ROOT/'docs/testing.md').read_text())


class RecordTests(unittest.TestCase):
    def test_a_changed_input_a_replaced_image_and_a_missing_file_are_stale(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tree(root)
            self.assertEqual(drawn_record.problems('figures', root=root), [])
            (root/'data.json').write_text('{"n": 2}')
            self.assertEqual(drawn_record.problems('figures', root=root),
                             ['data.json changed since the images were drawn'])
            tree(root)
            (root/'assets/a.png').write_text('other pixels')
            self.assertEqual(drawn_record.problems('figures', root=root),
                             ['assets/a.png is not the file the last draw wrote'])
            (root/'assets/a.png').unlink()
            self.assertIn('in the record but not in the repository', drawn_record.problems('figures', root=root)[0])
            self.assertIn('no record of a draw', drawn_record.problems('map', root=root)[0])

    def test_a_new_figure_or_input_without_an_entry_is_found_when_the_script_gives_its_lists(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tree(root)
            (root/'assets/b.png').write_text('new')
            found = drawn_record.problems('figures', [root/'data.json', root/'draw.py'],
                                          [root/'assets/a.png', root/'assets/b.png'], root=root)
            self.assertEqual(found, ['assets/b.png is not in the record'])

    def test_drawing_some_of_the_images_does_not_hide_a_changed_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tree(root)
            (root/'draw.py').write_text('# draws differently\n')
            (root/'assets/a.png').write_text('new pixels')
            drawn_record.write('figures', [root/'data.json', root/'draw.py'], [root/'assets/a.png'], HERE,
                               root=root, partial=True)
            self.assertEqual(drawn_record.problems('figures', root=root),
                             ['draw.py changed since the images were drawn'])

    def test_the_place_is_part_of_the_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tree(root)
            self.assertTrue(drawn_record.same_place('figures', HERE, root=root))
            self.assertFalse(drawn_record.same_place('figures', THERE, root=root))
            self.assertFalse(drawn_record.same_place('map', HERE, root=root))


class CheckExitTests(unittest.TestCase):
    """figure_pins.check_exit with a record: the record decides first, bytes only where the images were drawn."""

    def code(self, bad, stale, place):
        libraries, _ = figure_pins.pinned()
        saved = (figure_pins.installed, drawn_record.problems, drawn_record.drawn_on, drawn_record.read)
        figure_pins.installed = lambda name: libraries[name]
        drawn_record.problems = lambda *record: stale
        drawn_record.drawn_on = lambda: place
        drawn_record.read = lambda root=None: {'figures': {'drawn_on': HERE}}
        out, err = io.StringIO(), io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = figure_pins.check_exit(bad, 'redraw', ('figures', [], []))
        finally:
            figure_pins.installed, drawn_record.problems, drawn_record.drawn_on, drawn_record.read = saved
        return code, out.getvalue() + err.getvalue()

    def test_bytes_that_differ_on_another_machine_pass_by_the_record(self):
        code, text = self.code(['a.png'], [], THERE)
        self.assertEqual(code, 0, text)
        self.assertIn('OK by the record', text)
        self.assertIn(THERE, text)
        self.assertIn(HERE, text)

    def test_bytes_that_differ_where_the_images_were_drawn_are_stale(self):
        code, text = self.code(['a.png'], [], HERE)
        self.assertEqual(code, 1)
        self.assertIn('STALE: a.png', text)

    def test_a_stale_record_fails_on_any_machine_even_with_identical_bytes(self):
        for place in (HERE, THERE):
            code, text = self.code([], ['data.json changed since the images were drawn'], place)
            self.assertEqual(code, 1, place)
            self.assertIn('STALE: data.json changed', text)


if __name__ == '__main__':
    unittest.main()
