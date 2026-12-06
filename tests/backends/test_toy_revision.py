"""The toy model records a fixed revision; next read backends/fake.py."""
import tempfile
import unittest
from tests.framework_support import ROOT


class ToyRevisionTests(unittest.TestCase):
    def test_revision_is_fixed_documented_and_outside_the_fingerprint(self):
        from agentic_model_editing import __version__
        from agentic_model_editing.backends.fake import FakeSubject
        subject=FakeSubject()
        self.assertEqual(subject.revision,'v1')
        self.assertEqual(subject.name,'toy-residual-v1')
        self.assertNotIn(__version__,subject.revision)      # a release must not change toy records
        self.assertNotIn('revision',subject._fingerprint_state()['attributes'])
        self.assertIn('`v1`',(ROOT/'docs/builtins/fake.md').read_text())

    def test_a_toy_run_records_the_revision(self):
        from agentic_model_editing import run
        with tempfile.TemporaryDirectory() as tmp:
            record=run(controller='null',out=tmp,limit=2)
        self.assertEqual(record['subject']['revision'],'v1')
        self.assertEqual(record['model_revision'],'v1')
