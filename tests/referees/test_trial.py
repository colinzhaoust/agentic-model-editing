"""Trial records cannot be promoted to improvement claims."""
import tempfile
import unittest
from tests.framework_support import ROOT
from agentic_model_editing import run, validate_result


class TrialTests(unittest.TestCase):
    def test_tampered_trial_claim_is_invalid(self):
        with tempfile.TemporaryDirectory() as directory:
            record=run(problem='toy.habit',controller='grid.route',limit=100,out=directory)
            record['verdict']['claim']=True
            record['verdict']['claim_refused']=[]
            self.assertIn('trial runs cannot claim',validate_result(record))
