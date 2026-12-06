"""Caps, refusal recovery and one-call turns; next read harness/loop.py."""
import json
from pathlib import Path
import tempfile
import unittest
from tests.framework_support import ROOT
from agentic_model_editing import Session, PassMeter
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing.registry import get
from agentic_model_editing.harness.caps import Caps, Tracker
from agentic_model_editing.harness.clients import ScriptedClient
from agentic_model_editing.harness.loop import run_agent
from agentic_model_editing.harness.trajectory import Trajectory, events


class LoopTests(unittest.TestCase):
    def run_calls(self,calls,caps=None,budget=0):
        with tempfile.TemporaryDirectory() as tmp:
            session = Session(FakeSubject(meter=PassMeter(budget)),get('toy.habit').call())
            log = Trajectory(Path(tmp)/'traj.jsonl')
            result = run_agent(session,ScriptedClient(calls),task_prompts=['system','task'],caps=caps or Caps(max_format_errors=10),
                               price=(0,0),log=log,output=lambda text:None)
            return session,result,events(log.path)

    def test_unknown_bad_arguments_and_refused_pass_recover(self):
        calls = [dict(name='unknown',args={}),dict(name='status',args='bad-json'),
                 dict(name='read.residual',args={'layer':1,'prompts':['x']}),
                 dict(name='commit',args={'policy':[]}),dict(name='confirm',args={})]
        session,result,rows = self.run_calls(calls)
        self.assertTrue(session.closed)
        self.assertEqual(result['steps'],5)
        self.assertEqual(session.passes_used,0)
        errors = [r['result']['error']['type'] for r in rows if r['type']=='tool' and 'error' in r['result']]
        self.assertEqual(errors,['ValueError','JSONDecodeError','BudgetExceeded'])

    def test_one_tool_per_turn_and_truncation(self):
        calls = [dict(name='commit',args={'policy':[]},id='a'),dict(name='confirm',args={},id='b')]
        session,result,rows = self.run_calls([dict(tool_calls=calls),dict(tool_calls=[calls[1]],stop_reason='length')])
        self.assertFalse(session.closed)
        self.assertEqual(session.committed,[])
        self.assertEqual([r['executed'] for r in rows if r['type']=='tool'],[True,False,False])

    def test_each_cap_prevents_next_model_call(self):
        for key,value in [('max_steps',1),('max_tokens',5),('max_in_tokens',3),('max_out_tokens',2),('max_dollars',.1),('max_format_errors',1)]:
            caps = Caps(**{key:value})
            reply = dict(tool_calls=[dict(name='invalid',args={})],usage=dict(input_tokens=3,output_tokens=2,cost=.1))
            session,result,rows = self.run_calls([reply,dict(name='confirm',args={})],caps)
            self.assertTrue(result['reason'].startswith('cap:'),key)
            self.assertEqual(result['steps'],1,key)
        now = [0.]
        tracker = Tracker(Caps(max_seconds=1),(0,0),clock=lambda:now[0])
        now[0] = 1.
        self.assertEqual(tracker.hit(),'seconds')
        with self.assertRaisesRegex(ValueError,'unknown model price'):
            Tracker(Caps(),None)
        Tracker(Caps(max_tokens=1),None)
        with self.assertRaises(ValueError):
            Tracker(Caps(max_dollars=float('nan')),(0,0))

    def test_stop_without_tools_and_sealed_items(self):
        session,result,rows = self.run_calls([dict(name='items',args={'split':'confirm'}),dict(text='finished')])
        self.assertFalse(session.closed)
        self.assertFalse(session.violations)
        self.assertEqual(result['reason'],'model_stop')
        self.assertIn('error',next(r['result'] for r in rows if r['type']=='tool'))

    def test_non_json_arguments_return_an_error_and_continue(self):
        session,result,rows = self.run_calls([dict(name='status',args={'x':float('nan')}),
                                               dict(name='commit',args={'policy':[]}),dict(name='confirm',args={})])
        self.assertTrue(session.closed)
        self.assertIn('error',next(r['result'] for r in rows if r['type']=='tool'))
