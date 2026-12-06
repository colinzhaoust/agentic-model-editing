"""Quickstart output is captured from the scripted driver; next read docs/llm-agents.md."""
import re
import tempfile
import unittest
from tests.framework_support import ROOT, cli


class QuickstartTests(unittest.TestCase):
    def test_scripted_output_matches_docs(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = cli('agent','run','--problem','toy.habit','--provider','scripted','--script',ROOT/'examples/agent_script.json','--out',tmp)
        self.assertEqual(result.returncode,0,result.stderr)
        text = (ROOT/'docs/llm-agents.md').read_text()
        recorded = re.search(r'<!-- scripted-output -->\n\n```text\n(.*?)```',text,re.S).group(1)
        self.assertEqual(recorded,result.stdout)
