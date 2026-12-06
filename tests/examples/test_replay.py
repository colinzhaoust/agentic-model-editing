"""Exercise replay success, disagreement, stored samples and the published summary."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from tests.framework_support import ROOT, SRC
from tests.examples.stored_fixture import stored_run


class ReplayTests(unittest.TestCase):
    def invoke(self, directory, wrong=False):
        stored_run(directory, wrong)
        output = Path(directory)/'output'
        command = [sys.executable, str(ROOT/'examples/replay_stored_run/replay.py'),
                   '--items', str(Path(directory)/'items.jsonl'), '--replies', str(Path(directory)/'replies_confirmation.jsonl'),
                   '--policy', str(Path(directory)/'policy.json'), '--model', 'fake', '--out', str(output)]
        result = subprocess.run(command, env=dict(os.environ, PYTHONPATH=str(SRC)), capture_output=True, text=True)
        return result, json.loads((output/'parity.json').read_text()) if (output/'parity.json').exists() else None

    def test_whole_replay(self):
        with tempfile.TemporaryDirectory() as directory:
            result, report = self.invoke(directory)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(report['passed'])
            self.assertEqual(report['routes']['identical'], 4)
            self.assertEqual(report['readouts']['max_absolute_difference'], 0)
            self.assertEqual(report['arms']['frozen']['identical_text'], 4)
            self.assertEqual(report['arms']['frozen']['framework_score'], .75)

    def test_wrong_stored_credit_exits_one(self):
        with tempfile.TemporaryDirectory() as directory:
            result, report = self.invoke(directory, True)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertFalse(report['passed'])
            self.assertEqual(report['arms']['unedited']['identical_credit'], 3)
            self.assertEqual(report['arms']['unedited']['differences'][0]['id'], 'dev_confirm-0')

    def test_published_case_weighted_summary(self):
        from agentic_model_editing.stats import mean_score
        correct, counts = [41, 116, 26, 31], [45, 154, 36, 36]
        scores = [float(i < yes) for yes, n in zip(correct, counts) for i in range(n)]
        cases = [str(c) for c, n in enumerate(counts) for _ in range(n)]
        self.assertAlmostEqual(mean_score(scores, cases, 'mean_over_cases'), .8119227994227994)
        self.assertEqual(sum(counts), 271)

    def test_supplied_sample_credits(self):
        path = ROOT.parent/'reference/replay/stored_run_sample.json'
        if not path.exists():
            self.skipTest('private reference sample is not distributed with the repository')
        from agentic_model_editing import Item, Reply
        from agentic_model_editing.registry import get
        sample = json.loads(path.read_text())
        items = {r['id']: Item(r['id'], r['qgroup'], r) for r in sample['items_sample']}
        for row in sample['replies_sample']:
            for arm in ('unedited', 'frozen'):
                self.assertEqual(get('answer_line_alias').call(items[row['handle']], Reply(row[arm]['text'])), float(row[arm]['credit']))

    def test_whole_replay_missing_probe(self):
        from contextlib import redirect_stdout
        import io
        from types import SimpleNamespace
        from unittest.mock import patch
        from agentic_model_editing.backends.fake import FakeSubject
        spec=importlib.util.spec_from_file_location('stored_replay_example',ROOT/'examples/replay_stored_run/replay.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            directory=Path(directory)
            _,replies,bundle=stored_run(directory)
            bundle['readouts']['available']=dict(kind='probe',input='last_prompt_residual',layer=1,
                mu=[0.]*12,sd=[1.]*12,w=[0.]*12,b=1.,threshold=.5,comparator='ge')
            old=bundle['root']
            bundle['root']={'if':{'readout':'available'},'then':old,'else':old,'missing':'abstain'}
            (directory/'policy.json').write_text(json.dumps(bundle))
            replies[-1]['frozen']={'text':'','credit':False};replies[-1]['chosen_route']='abstain'
            (directory/'replies_confirmation.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in replies))
            original=FakeSubject.read_hidden_state
            def missing(subject,prompts,layer):
                rows=original(subject,prompts,layer)
                return [None if 'assume\n' in p[-1]['content'] else row for p,row in zip(prompts,rows)]
            args=SimpleNamespace(items=str(directory/'items.jsonl'),replies=str(directory/'replies_confirmation.jsonl'),
                policy=str(directory/'policy.json'),model='fake',out=str(directory/'output'),limit=None,date='10 Nov 2026',dtype='bfloat16',device='cuda')
            with patch.object(FakeSubject,'read_hidden_state',missing),redirect_stdout(io.StringIO()):
                self.assertEqual(module.replay(args),0)
            report=json.loads((directory/'output/parity.json').read_text())
            self.assertEqual(report['routes']['actual_counts']['abstain'],1)
            self.assertEqual(report['routes']['identical'],4)
            self.assertEqual(report['readouts']['max_absolute_difference'],0)

    def test_grader_parity_command(self):
        with tempfile.TemporaryDirectory() as directory:
            stored_run(directory,True)
            result=subprocess.run([sys.executable,str(ROOT/'examples/replay_stored_run/grader_parity.py'),
                '--items',str(Path(directory)/'items.jsonl'),'--replies',str(Path(directory)/'replies_confirmation.jsonl')],
                env=dict(os.environ,PYTHONPATH=str(SRC)),capture_output=True,text=True)
            self.assertEqual(result.returncode,1,result.stderr)
            self.assertEqual(json.loads(result.stdout)['unedited']['identical_credit'],3)
