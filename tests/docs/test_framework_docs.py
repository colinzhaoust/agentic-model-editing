"""Execute every marked Python/console documentation block in a fresh directory."""
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from tests.framework_support import ROOT, SRC
from tests.backends.test_framework_hf import AVAILABLE


class DocumentationTests(unittest.TestCase):
    def execute(self, language, code, seed=None):
        with tempfile.TemporaryDirectory() as tmp:
            env=dict(os.environ,PYTHONPATH=os.pathsep.join([str(SRC),str(ROOT)]),PYTHONDONTWRITEBYTECODE='1',TOKENIZERS_PARALLELISM='false')
            if seed is not None:
                env['PYTHONHASHSEED'] = str(seed)
            outputs = []
            if language=='python':
                if '# tested: hf' in code:
                    if not AVAILABLE:
                        self.skipTest('optional backend documentation requires torch/transformers/tokenizers')
                    code='from tests.backends.test_framework_hf import tiny_subject\ns = tiny_subject()\nmodel, tokenizer = s.native, s.tokenizer\n'+code
                commands=[[sys.executable,'-c',code]]
            else:
                commands=[]
                for line in code.splitlines():
                    if not line.strip() or line.lstrip().startswith('#'):
                        continue
                    tokens=shlex.split(line)
                    if tokens[0]=='ame':
                        tokens=[sys.executable,'-m','agentic_model_editing']+tokens[1:]
                    elif tokens[0]=='python':
                        tokens[0]=sys.executable
                    commands.append(tokens)
            for command in commands:
                result=subprocess.run(command,cwd=tmp,env=env,capture_output=True,text=True,timeout=60)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                outputs.append(result.stdout)
            return outputs

    def test_every_documentation_page_has_a_tested_example(self):
        for path in (ROOT/'docs').rglob('*.md'):
            self.assertIn('# tested',path.read_text(),path.name)

    def test_reference_loop_is_43_lines(self):
        text=(ROOT/'examples/agent_loop.py').read_text()
        self.assertEqual(len(text.splitlines()),43)
        self.assertIn('43-line', (ROOT/'docs/llm-agents.md').read_text())
        self.assertIn('"action": "items"',text)
        self.assertIn('"action": "problem"',text)

    def test_complete_transcript(self):
        from tests.framework_support import cli
        transcript=[json.loads(line) for line in (ROOT/'examples/serve_transcript.jsonl').read_text().splitlines()]
        requests=[entry['request'] for entry in transcript]
        with tempfile.TemporaryDirectory() as tmp:
            config=Path(tmp)/'config.json';config.write_text(json.dumps({'out':str(Path(tmp)/'run')}))
            result=cli('serve',config,input='\n'.join(json.dumps(r) for r in requests)+'\n')
            self.assertEqual(result.returncode,0,result.stderr)
            actual=[json.loads(line) for line in result.stdout.splitlines()]
            for raw, parsed in zip(result.stdout.splitlines(), actual):
                self.assertEqual(raw, json.dumps(parsed, sort_keys=True))
            for raw, parsed in zip((ROOT/'examples/serve_transcript.jsonl').read_text().splitlines(), transcript):
                self.assertEqual(raw, json.dumps(parsed, sort_keys=True))
            for index,(entry,response) in enumerate(zip(transcript,actual)):
                self.assertEqual(entry['response']['ok'],response['ok'])
                if entry['request']['action'] != 'confirm':
                    from agentic_model_editing.display import canonical
                    self.assertEqual(canonical(entry['response']),canonical(response))
                else:
                    for key in ('verdict','policy','controls','passes'):
                        from agentic_model_editing.display import canonical
                        self.assertEqual(canonical(entry['response']['result'][key]),canonical(response['result'][key]),key)
            self.assertEqual(len(actual),len(transcript))


def make_test(language, code, expected=None):
    def test(self):
        first = self.execute(language,code,1)
        self.assertEqual(first, self.execute(language,code,987654321))
        if expected is not None:
            self.assertEqual(''.join(first).strip(), expected.strip())
    return test


for path in sorted((ROOT/'docs').rglob('*.md')):
    fences = list(re.finditer(r'```(python|console|bash|text)\n(.*?)```',path.read_text(),re.S))
    for index, match in enumerate(fences):
        language, code = match.groups()
        if language != 'text' and '# tested' in code:
            expected = fences[index+1][2] if index+1 < len(fences) and fences[index+1][1]=='text' else None
            setattr(DocumentationTests,'test_'+path.stem.replace('-','_')+'_'+str(index),make_test(language,code,expected))
