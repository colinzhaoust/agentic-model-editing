"""Both module entry points print the command's help (a reviewer found `-m agentic_model_editing.cli` silent)."""
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class ModuleEntryTests(unittest.TestCase):
    def test_both_entry_points_print_help(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'), PYTHONDONTWRITEBYTECODE='1')
        for module in ('agentic_model_editing', 'agentic_model_editing.cli'):
            r = subprocess.run([sys.executable, '-m', module, '--help'], env=env, capture_output=True, text=True,
                               timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn('usage: ame', r.stdout)


if __name__ == '__main__':
    unittest.main()
