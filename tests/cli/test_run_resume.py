"""Config flags, group trials and real process termination between arms."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from tests.framework_support import ROOT, SRC, cli
from agentic_model_editing import run


class CommandTests(unittest.TestCase):
    def test_flags_override_config_and_resolve_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'config.json'
            path.write_text(json.dumps({'problem':'toy.clean','controller':'grid.steer','seed':9}))
            result=cli('run',path,'--problem','toy.habit','--controller','fixed','-C','policy=[]','--limit','2',
                       '--seed','3','--model','fake','-P','seed=1','--out',Path(directory)/'run')
            self.assertEqual(result.returncode,0,result.stderr)
            record=json.loads((Path(directory)/'run/result.json').read_text())
            self.assertEqual(record['config']['problem']['name'],'toy.habit')
            self.assertEqual(record['config']['seed'],3)
            self.assertEqual(record['config']['budget'],25)
            self.assertTrue(record['trial'])
            self.assertFalse(record['verdict']['claim'])
            self.assertEqual(len(set(record['edited']['groups'])),2)
            self.assertTrue(result.stdout.startswith('arm          score'))

    def test_resume_completed_and_refuse_seed_change(self):
        with tempfile.TemporaryDirectory() as directory:
            first=run(controller='null',out=directory,limit=3)
            transcript=(Path(directory)/'trajectory.jsonl').read_text()
            self.assertEqual(first,run(controller='null',out=directory,limit=3))
            self.assertEqual((Path(directory)/'trajectory.jsonl').read_text(),transcript)
            with self.assertRaisesRegex(ValueError,'resume mismatch: (config|seed)'):
                run(controller='null',out=directory,limit=3,seed=1)

    def test_kill_between_arms_then_resume(self):
        with tempfile.TemporaryDirectory() as directory:
            directory=Path(directory);out=directory/'interrupted'
            code='''import os, sys
from pathlib import Path
from agentic_model_editing import run
import agentic_model_editing.checkpoint as checkpoint
original = checkpoint.atomic_json
def exit_after_arm(path, value):
    original(path, value)
    if Path(path).name.startswith('arm-'):
        os._exit(73)
checkpoint.atomic_json = exit_after_arm
run(controller='null', out=sys.argv[1], limit=3)
'''
            process=subprocess.run([sys.executable,'-c',code,str(out)],
                                   env=dict(os.environ,PYTHONPATH=str(SRC)),
                                   capture_output=True, text=True, timeout=120)
            self.assertEqual(process.returncode,73,process.stderr)
            self.assertFalse((out/'result.json').exists())
            journals=list(out.glob('arm-*.jsonl'))
            self.assertEqual(len(journals),1)
            self.assertEqual(len(journals[0].read_text().splitlines()),6)
            # The child loaded a fresh registry; a long-lived parent can register
            # the same components in another order. Force that interleaving.
            from agentic_model_editing.registry import COMPONENTS, builtins
            builtins()
            original_components = dict(COMPONENTS)
            try:
                COMPONENTS.clear()
                COMPONENTS.update(reversed(list(original_components.items())))
                import io
                from contextlib import redirect_stderr
                diagnostic = io.StringIO()
                with redirect_stderr(diagnostic):
                    recovered=run(controller='null',out=str(out),limit=3)
                self.assertIn('Reused finished arm:', diagnostic.getvalue())
                self.assertNotRegex(diagnostic.getvalue(), r'arm-[0-9a-f]{64}')
            finally:
                COMPONENTS.clear()
                COMPONENTS.update(original_components)
            clean=run(controller='null',out=str(directory/'clean'),limit=3)
            for key in ('edited','controls','policy','verdict','passes','data_sha256','components','code_version'):
                self.assertEqual(recovered[key],clean[key],key)

    def test_json_string_fallback(self):
        from agentic_model_editing.cli import key_values
        self.assertEqual(key_values(['x=[1,2]','y=true','z=cuda']),dict(x=[1,2],y=True,z='cuda'))

    def test_item_journal_survives_failure_within_arm(self):
        from unittest.mock import patch
        from agentic_model_editing.backends.fake import FakeSubject
        original=FakeSubject._forward
        calls=[]
        def fail_second(subject,prompt):
            calls.append(prompt)
            if len(calls)==2:
                raise RuntimeError('interrupted during arm')
            return original(subject,prompt)
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(FakeSubject,'_forward',fail_second):
                with self.assertRaisesRegex(RuntimeError,'interrupted during arm'):
                    run(controller='null',out=directory,limit=3)
            journals=list(Path(directory).glob('arm-*.jsonl'))
            self.assertEqual(len(journals),1)
            self.assertEqual(len(journals[0].read_text().splitlines()),1)
            self.assertFalse(list(Path(directory).glob('arm-*.json')))
