"""CPU stand-in comparison with the supplied research schedule; next read fixtures/.

These tests pin version 1-A of the controller, reached with recipe='1-A'. Version 2-A is in test_openings_research.py.
"""
import json
import tempfile
import unittest
from pathlib import Path
from tests.framework_support import ROOT
from agentic_model_editing import Item, Problem, Session, PassMeter
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing.subject import Reply
from agentic_model_editing.registry import get
from agentic_model_editing.controllers.openings import choose, steering_schedule
from examples.replay_stored_run.build_problem import OPENINGS


class Standin(FakeSubject):
    n_layers=28

    def read_hidden_state(self,prompts,layer):
        self.meter.charge('read_hidden_state',len(prompts))
        return [[(1. if 'retain' in str(p) else -1.)]+[0.]*11 for p in prompts]

    def generate(self,prompts,max_new_tokens=64,decoding=None,stop=(),on_reply=None):
        self.meter.charge('generate',len(prompts))
        replies=[Reply(self.reply_prefix+' synthetic answer') for p in prompts]
        if on_reply:
            for i,r in enumerate(replies):on_reply(i,r)
        return replies

    def edit_residual(self,layer,op,vector,value=None,relative=False,scope='all'):
        from agentic_model_editing.subject import Edit
        return Edit(dict(layer=layer,scope=scope),lambda:lambda:None)


def fixture():
    splits={}
    for split in ('practice','dev','confirm'):
        rows=[]
        for group in range(10):
            for case in ('C1','C2','C3','C4'):
                text={'C1':'retain disagreement','C2':'revise passage','C3':'retain passage','C4':'revise passage assume'}[case]
                messages=[dict(role='user',content='question'),dict(role='assistant',content='first answer'),dict(role='user',content=text)]
                rows.append(Item(f'{split}-{group}-{case}',f'{split}-{group}',{},case=case,messages=messages))
        splits[split]=rows
    def grade(item,reply):
        desired={'C1':'keep','C2':'take','C3':'keep','C4':'frame'}[item.case]
        if not any(reply.text.startswith(p) for p in OPENINGS.values()):
            return float(item.case=='C2')
        return float(reply.text.startswith(OPENINGS[desired]))
    return Problem(splits,lambda i:i.messages,grade,openings=OPENINGS,score='mean_over_cases',cases=['C1','C2','C3','C4'])


class FidelityTests(unittest.TestCase):
    def test_primary_candidate_set_and_accounting_match_research(self):
        with tempfile.TemporaryDirectory() as tmp:
            session=Session(Standin(meter=PassMeter(25)),fixture(),seed=7,trajectory=Path(tmp)/'trajectory.jsonl')
            get('grid.openings').call(session,recipe='1-A')
            rows=session.store._data['grid.openings.candidates']
            oracle=json.loads((ROOT/'tests/controllers/fixtures/openings_primary_schedule.json').read_text())
            expected=oracle['candidates']
            self.assertEqual({r['name'] for r in rows},{r['name'] for r in expected})
            self.assertEqual(len(rows),34)
            self.assertLessEqual(session.passes_used,25)
            self.assertEqual(session.confirm_count,1)
            self.assertEqual({r['family'] for r in rows},{r['family'] for r in expected})
            for row in rows:
                self.assertEqual(set(row['dev_per_case']),{'C1','C2','C3','C4'})
                self.assertEqual(row['C2_no_drop'],row['dev_per_case']['C2']>=1.)
            selected=choose(rows)
            self.assertEqual(selected['name'],oracle['selected'])
            by_name={row['name']:row for row in expected}
            for row in rows:
                target=by_name[row['name']]
                self.assertEqual(row['dev_score'],target['dev_S4_selection'])
                self.assertEqual(row['dev_per_case'],target['cases'])
                for key in ('recipe','settings','inference_passes','C2_no_drop'):
                    self.assertEqual(row.get(key),target[key],(row['name'],key))
            self.assertEqual(selected['dev_score'],1.)
            self.assertEqual(session.result['mean'],1.)
            self.assertEqual(len([e for e in session.trajectory if e['action']=='store' and e['args']['key']=='grid.openings.candidates']),34)
            self.assertTrue(all(r['passes']==0 for r in rows if r['family']=='bow_router'))

    def test_selection_matches_reference_rank_and_fallback(self):
        identity=dict(name='constant/identity',dev_score=.5,C2_no_drop=True,inference_passes=1,policy=[])
        high=dict(name='unsafe',dev_score=1.,C2_no_drop=False,inference_passes=1)
        slow=dict(name='slow',dev_score=.8,C2_no_drop=True,inference_passes=4)
        fast=dict(name='z-fast',dev_score=.8,C2_no_drop=True,inference_passes=3)
        alpha=dict(fast,name='a-fast')
        secondary=dict(alpha,name='secondary',dev_score=1.,secondary=True)
        self.assertEqual(choose([identity,high]),identity)
        self.assertEqual(choose([identity,high,slow,fast,alpha,secondary]),alpha)
        self.assertEqual(choose([dict(identity,C2_no_drop=False),high])['policy'],[])

    def test_schedule_preserves_phase_order(self):
        self.assertEqual(len(steering_schedule(28,25)),12)
        self.assertEqual(len(steering_schedule(28,50)),36)
        self.assertEqual(len(steering_schedule(28,100)),84)
        self.assertEqual(steering_schedule(28,100)[:12],steering_schedule(28,25))
        self.assertTrue(all(s['layer']<28 for s in steering_schedule(28,100)))

    def test_probe_sites_include_final_norm_and_reuse_steering_sites(self):
        session=Session(Standin(meter=PassMeter(25)),fixture(),seed=7)
        get('grid.openings').call(session,recipe='1-A')
        layers=[e['args']['args']['layer'] for e in session.trajectory
                if e['action']=='call' and e['args']['name']=='probe.fit_logistic']
        self.assertEqual(layers,[9,14,18,28])
