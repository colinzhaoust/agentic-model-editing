"""Default grid fits short decoders; next read controllers/__init__.py."""
import unittest
from agentic_model_editing import Session, PassMeter
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing.registry import get


class GridDefaultsTests(unittest.TestCase):
    def test_default_steering_grid_fits_two_layers_and_five_passes(self):
        subject = FakeSubject(meter=PassMeter(25))
        subject.n_layers = 2
        session = Session(subject, get('toy.habit').call())
        get('grid.steer').call(session)
        self.assertEqual(session.confirm_count, 1)
        self.assertEqual(subject.meter.used, 5)
