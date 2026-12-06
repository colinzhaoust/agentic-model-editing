"""Offline acceptance for API, shell and replay drivers; next read harness/loop.py."""
import io
import json
import tempfile
import unittest
from pathlib import Path
from tests.framework_support import cli


class HarnessTests(unittest.TestCase):
    def test_scripted_shell_serve_parity_and_replay(self):
        from agentic_model_editing.serve import serve
        calls = [{'name': 'read.residual', 'args': {'prompts': ['signal B strength 2 habit'], 'layer': 1}},
                 {'name': 'evaluate', 'args': {'policy': []}},
                 {'name': 'commit', 'args': {'policy': []}}, {'name': 'confirm', 'args': {}}]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root/'script.json'
            script.write_text(json.dumps(calls))
            agent, shell, server = [root/k for k in ('agent','shell','server')]
            result = cli('agent','run','--provider','scripted','--script',script,'--out',agent)
            self.assertEqual(result.returncode, 0, result.stderr)
            result = cli('session','start','--out',shell)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('do not read files outside', (shell/'TASK.md').read_text().lower())
            for call in calls:
                name, args = call['name'], call['args']
                cmd = ('session','call',shell,name,'--json',json.dumps(args)) if '.' in name else ('session',name,shell)
                if name in ('commit','evaluate'):
                    cmd += ('--policy','[]')
                result = cli(*cmd)
                self.assertEqual(result.returncode, 0, result.stderr)
            requests = [dict(action='call', name=c['name'], args=c['args']) if '.' in c['name'] else dict(action=c['name'], **c['args']) for c in calls]
            self.assertEqual(serve({'out':str(server)}, io.StringIO('\n'.join(map(json.dumps,requests))), io.StringIO()),0)
            records = [json.loads((d/'result.json').read_text()) for d in (agent,shell,server)]
            for record in records:
                record.pop('utc_time')
            self.assertEqual(records[0], records[1])
            self.assertEqual(records[0], records[2])
            for mode in ([], ['--fake-model']):
                result = cli('agent','replay',agent,*mode)
                self.assertEqual(result.returncode, 0, result.stderr)
            events = [json.loads(s) for s in (shell/'traj.jsonl').read_text().splitlines()]
            self.assertTrue(all(e.get('source') == 'shell' for e in events if e['type']=='tool'))

    def test_cap_does_not_confirm_unless_requested(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root/'script.json'
            script.write_text('[{"name":"status","args":{}}]')
            for confirm in (False, True):
                out = root/str(confirm)
                result = cli('agent','run','--provider','scripted','--script',script,'--max-steps','1','--out',out,
                             *(['--confirm-on-cap'] if confirm else []))
                self.assertEqual(result.returncode,0,result.stderr)
                record = json.loads((out/'result.json').read_text())
                self.assertEqual(record['status'], 'confirmed' if confirm else 'not_confirmed')
                self.assertEqual(record['policy'], [])

    def test_manifest_reload_and_tampered_replay(self):
        from examples.replay_stored_run.build_problem import build_problem
        from tests.examples.test_build_problem import stored_rows
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root/'items.jsonl'
            source.write_text(''.join(json.dumps(row)+'\n' for row in stored_rows()))
            manifest = build_problem(source,root/'data')
            out = root/'session'
            result = cli('session','start','--problem-file',manifest,'--limit','1','--out',out)
            self.assertEqual(result.returncode,0,result.stderr)
            for args in [('commit','--policy','[]'),('confirm',),('status',)]:
                result = cli('session',args[0],out,*args[1:])
                self.assertEqual(result.returncode,0,result.stderr)
            self.assertNotIn(str(root),(out/'session.json').read_text())
            result = cli('agent','replay',out)
            # Shell status after confirmation is still logged, so exit need not be last.
            self.assertEqual(result.returncode,0,result.stderr)
            result = cli('session','confirm',out)
            self.assertEqual(result.returncode,1)
            rows = [json.loads(line) for line in (out/'traj.jsonl').read_text().splitlines()]
            next(r for r in rows if r['type']=='tool')['result_sha256'] = 'tampered'
            (out/'traj.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
            result = cli('agent','replay',out)
            self.assertEqual(result.returncode,1)
            self.assertIn('mismatch',result.stderr)

    def test_nonconfirmed_and_cap_replay_both_modes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root/'script.json'
            script.write_text('[{"name":"status","args":{}}]')
            for extra in ([],['--max-steps','1'],['--max-steps','1','--confirm-on-cap']):
                out = root/str(len(extra))
                result = cli('agent','run','--provider','scripted','--script',script,'--out',out,*extra)
                self.assertEqual(result.returncode,0,result.stderr)
                for mode in ([],['--fake-model']):
                    result = cli('agent','replay',out,*mode)
                    self.assertEqual(result.returncode,0,result.stderr)
