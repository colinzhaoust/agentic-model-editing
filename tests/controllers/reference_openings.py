"""CPU adapter for the supplied research script; next read test_openings_fidelity.py.

Run with the research script path to regenerate an independent synthetic oracle.
This adapter uses perfect read-outs and fixed replies, never a model or training data.
"""
import contextlib
import importlib.util
import json
import sys
import types
from pathlib import Path


class ReferenceFixture:
    def __init__(self):
        self.state = None

    def _fold_seed(self, seed):
        assert seed == 7

    def budget_scope(self, *args):
        return contextlib.nullcontext()

    def grid_checkpoint(self, key, state=None):
        if state is not None:
            self.state = state
        return self.state

    def grid_info(self, *args):
        return dict(cohort_passes=[1,1,1],max_passes=25,capabilities=['steer'],
                    passes=0,layers=list(range(1,29)),pos_ids=[],neg_ids=[])

    def capture(self, *args, **kwargs):
        return 'stand-in residuals'

    def reply_prefix(self, text):
        return text

    def fit_bow(self, ids, target, **kwargs):
        return dict(kind='bow',target=target,threshold=.5)

    def fit_probe(self, *args, **kwargs):
        return dict(kind='probe',target='keep',threshold=.5)

    def turn1_confidence(self, *args):
        return None

    def fit_combiner(self, *args, **kwargs):
        return dict(kind='unavailable',reason='No confidence fixture')

    def mean_direction(self, *args, **kwargs):
        return [1.]+[0.]*11

    def steer(self, vector, **settings):
        return settings

    def policy(self, root, **kwargs):
        return dict(root=root,**kwargs)

    def actions(self, policy):
        def choose(node, case):
            if 'action' in node:
                return node['action']
            condition=node['if'];target=condition['readout']
            positive={'passage':case!='C1','frame':case=='C4','keep':case in ('C1','C3')}[target]
            score=.99 if positive else .01
            above=score>=condition.get('threshold',policy['readouts'][target]['threshold'])
            return choose(node['then'] if above else node['else'],case)
        return [choose(policy['root'],case) for case in ('C1','C2','C3','C4')]

    def inference_cost(self, policy, ids):
        actions=set(self.actions(policy))
        return dict(passes=len(actions)+int(any(r['kind']=='probe' for r in policy.get('readouts',{}).values())))

    def evaluate(self, policy, ids, **kwargs):
        desired=['keep','take','keep','frame']
        actions=self.actions(policy)
        scores=[float(action==want if action not in ('identity','steer') else i==1)
                for i,(action,want) in enumerate(zip(actions,desired))]
        return dict(S4=sum(scores)/4,cases=dict(zip(('C1','C2','C3','C4'),scores)),
                    C2_no_drop=scores[1]>=1.,C2=scores[1],passes=0,pass_receipts=[])

    def commit(self, *args, **kwargs):
        return True

    def usage(self):
        return dict(receipts=[],passes=0)


def oracle(path):
    """Execute the supplied selection function, stubbing only its external tools."""
    spec=importlib.util.spec_from_file_location('research_grid',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    toolbox=types.ModuleType('toolbox.pushback_tools')
    toolbox.standard_controls=lambda policy: []
    from unittest.mock import patch
    with patch.dict(sys.modules,{'toolbox.pushback_tools':toolbox}):
        result=module.search_grid(ReferenceFixture(),25,['practice'],['dev'],['confirm'],7,routed_prompt_budget=0)
    keys=('name','family','recipe','settings','inference_passes','C2_no_drop','cases','dev_S4_selection')
    return dict(source='Supplied research search_grid executed with perfect synthetic read-outs and fixed replies; no model.',
                selected=result['frozen_name'],candidates=[{k:r[k] for k in keys} for r in result['candidate_table']])


if __name__=='__main__':
    print(json.dumps(oracle(Path(sys.argv[1])),indent=2))
