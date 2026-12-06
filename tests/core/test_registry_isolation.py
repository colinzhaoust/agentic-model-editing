"""Plugin lifetime regressions; next read registry.py."""
import importlib
import io
import sys
import unittest
from tests.framework_support import ROOT
from agentic_model_editing import registry


class IsolationTests(unittest.TestCase):
    def test_example_then_named_regressions(self):
        registry.builtins()
        before = dict(registry.COMPONENTS)
        sys.path.insert(0,str(ROOT/'examples/plugin_package'))
        self.addCleanup(sys.path.remove,str(ROOT/'examples/plugin_package'))
        for _ in range(2):
            with registry.isolated_registry():
                registry.discover(['mylab_ame'])
                self.assertIn('mylab.head',registry.COMPONENTS)
            self.assertEqual(before,registry.COMPONENTS)
            self.assertNotIn('mylab_ame',registry.DISCOVERY)
        suite = unittest.defaultTestLoader.loadTestsFromNames([
            'tests.cli.test_run_resume.CommandTests.test_kill_between_arms_then_resume',
            'tests.docs.test_fix4.DisplayTests.test_table_config_and_json_precision'])
        stream = io.StringIO()
        result = unittest.TextTestRunner(stream=stream).run(suite)
        self.assertTrue(result.wasSuccessful(),stream.getvalue())
