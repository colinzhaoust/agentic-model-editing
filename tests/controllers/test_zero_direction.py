"""A search that cannot fit a direction says so and spends nothing on it; next read controllers/__init__.py."""
import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from agentic_model_editing import run
from tests.problems.test_protected_cases import write_manifest


def quiet_run(**config):
    stderr=io.StringIO()
    with contextlib.redirect_stderr(stderr):
        record=run(**config)
    return record,stderr.getvalue()


class ZeroDirectionTests(unittest.TestCase):
    def test_missing_contrast_fields_warn_once_and_spend_only_the_identity_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=write_manifest(tmp,prompt_baselines={'plain':''},cases=['trigger','ordinary'])
            for controller,before in (('grid.steer',5),('grid.route',13)):
                record,stderr=quiet_run(problem={'file':str(path)},controller=controller,out=str(Path(tmp)/controller))
                self.assertEqual(record['policy'],[])
                self.assertLess(record['passes']['controller'],before)
                self.assertEqual(record['passes']['controller'],1,controller)      # the identity evaluation only
                self.assertEqual(stderr.count('warning: no steering direction'),1,stderr)
                self.assertIn('practice items have no contrast_positive / contrast_negative',stderr)
                self.assertIn('docs/add-a-problem.md',stderr)
                self.assertEqual(len(record['search_notes']),1)
                self.assertIn('contrast_positive',record['search_notes'][0])

    def test_contrast_fields_give_the_documented_search(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=write_manifest(tmp,contrast=True,prompt_baselines={'plain':''},cases=['trigger','ordinary'])
            record,stderr=quiet_run(problem={'file':str(path)},controller='grid.route',out=str(Path(tmp)/'run'))
            self.assertNotIn('warning',stderr)
            self.assertIn('route',record['policy'])
            self.assertEqual(record['search_notes'],[])
            toy,stderr=quiet_run(problem='toy.habit',controller='grid.route',out=str(Path(tmp)/'toy'))
            self.assertEqual((toy['passes']['controller'],toy['verdict']['claim'],stderr),(13,True,''))

    def test_direction_helper_returns_none_without_a_read(self):
        from agentic_model_editing import Session, PassMeter
        from agentic_model_editing.backends.fake import FakeSubject
        from agentic_model_editing.controllers import direction
        from agentic_model_editing.manifest import load_problem
        with tempfile.TemporaryDirectory() as tmp:
            session=Session(FakeSubject(meter=PassMeter(25)),load_problem(write_manifest(tmp)))
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertIsNone(direction(session,1))
            self.assertEqual(session.passes_used,0)
