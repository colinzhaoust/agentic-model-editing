import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parents[2] / "src"))
from agentic_model_editing.registry import isolated_registry, discover
import importlib
from agentic_model_editing.checks import check_tool, check_problem, check_referee, check_controller


class PluginTests(unittest.TestCase):
    def setUp(self):
        scope = isolated_registry()
        scope.__enter__()
        self.addCleanup(scope.__exit__, None, None, None)
        discover(['mylab_ame'])
        self.plugin = importlib.import_module('mylab_ame')

    def test_tool(self):
        check_tool(self.plugin.head).assert_ok()

    def test_problem(self):
        check_problem(self.plugin.task).assert_ok()

    def test_referee(self):
        check_referee(self.plugin.metric).assert_ok()

    def test_controller(self):
        check_controller(self.plugin.search).assert_ok()
