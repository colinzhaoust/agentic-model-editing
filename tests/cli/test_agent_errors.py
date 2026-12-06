"""A provider error must reach the user as one short message, never as a traceback, and never with a key."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class AgentErrorTests(unittest.TestCase):
    def run_cli(self, *args, env=None):
        environment = dict(os.environ, PYTHONPATH=str(ROOT / 'src'), PYTHONDONTWRITEBYTECODE='1')
        environment.update(env or {})
        with tempfile.TemporaryDirectory() as directory:
            return subprocess.run([sys.executable, '-m', 'agentic_model_editing', *args], cwd=directory,
                                  env=environment, capture_output=True, text=True, timeout=60)

    def test_missing_key_is_a_short_error(self):
        # Before the fix, the error handler raised UnboundLocalError on `scrub` for every agent/session error.
        result = self.run_cli('agent', 'run', '--problem', 'toy.habit', '--provider', 'openai', '--llm', 'gpt-x',
                              '--out', 'run', env={'OPENAI_API_KEY': ''})
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('Traceback', result.stderr)
        self.assertNotIn('UnboundLocalError', result.stderr)
        self.assertTrue(result.stderr.strip())

    def test_key_value_never_echoed(self):
        secret = 'sk-test-' + 'x' * 40
        result = self.run_cli('agent', 'run', '--problem', 'toy.habit', '--provider', 'openai', '--llm', 'gpt-x',
                              '--base-url', 'http://127.0.0.1:9', '--max-steps', '1', '--max-tokens', '10',
                              '--out', 'run', env={'OPENAI_API_KEY': secret})
        self.assertNotIn(secret, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
