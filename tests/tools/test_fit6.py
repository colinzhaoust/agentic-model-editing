"""Practice-only fitted readouts; next read tools/fitting.py."""
import unittest
from tests.framework_support import ROOT
from agentic_model_editing import Session, PassMeter
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing.registry import get


class FitTests(unittest.TestCase):
    def test_fit_determinism_cost_and_schema(self):
        for name, args, cost in [('probe.fit_logistic',dict(layer=1,field='trigger'),1),
                                 ('text.fit_bow',dict(field='trigger'),0)]:
            session = Session(FakeSubject(meter=PassMeter(5)),get('toy.habit').call(),seed=7)
            first = session.tools(name, **args)
            self.assertEqual(first, session.tools(name, **args))
            self.assertEqual(session.remaining, 5-2*cost)
            self.assertTrue(0 <= first['oof_balanced_accuracy'] <= 1)
            self.assertEqual(first['folds'], 5)
            self.assertIn('weights', first)
            schema = next(t for t in session.tool_schemas() if t['name']==name)['input_schema']
            self.assertNotIn('prompts',schema['properties'])
            self.assertNotIn('split',schema['properties'])

    def test_group_folds_no_dev_access_and_reusable_scores(self):
        from unittest.mock import patch
        from agentic_model_editing.tools.fitting import fold_ids
        groups = ['a','a','b','b','c','c','d','d']
        folds = fold_ids(groups,[0,0,1,1,0,0,1,1],2,7)
        self.assertEqual(folds[::2],folds[1::2])
        problem = get('toy.habit').call()
        subject = FakeSubject(meter=PassMeter(5))
        session = Session(subject,problem,seed=7)
        problem.items_by_split['dev'] = None
        problem.items_by_split['confirm'] = None
        fitted = session.tools('probe.fit_logistic',layer=1,field='trigger')
        self.assertGreater(fitted['oof_balanced_accuracy'],.9)
        prompts = [i['prompt'] for i in session.items('practice')]
        scores = session.tools('probe.linear_score',prompts=prompts,layer=1,**{k:fitted[k] for k in ('weights','bias','mean','std')})
        labels = [i['data']['trigger'] for i in session.items('practice')]
        self.assertGreater(sum((s>fitted['threshold'])==y for s,y in zip(scores,labels))/len(labels),.9)
        fitted = session.tools('text.fit_bow',field='trigger')
        scores = session.tools('text.bow_score',prompts=prompts,**{k:fitted[k] for k in ('weights','bias','vocabulary','field')})
        self.assertGreater(sum((s>fitted['threshold'])==y for s,y in zip(scores,labels))/len(labels),.9)
        with self.assertRaisesRegex(ValueError,'binary'):
            session.tools('text.fit_bow',field='missing')
        with self.assertRaisesRegex(ValueError,'folds'):
            session.tools('probe.fit_logistic',layer=1,folds=1000)

    def test_grid_options_match_session_fit_and_keep_default(self):
        from agentic_model_editing.controllers import route_fit
        for fit,name in [('logistic','probe.fit_logistic'),('bow','text.fit_bow')]:
            session = Session(FakeSubject(meter=PassMeter(25)),get('toy.habit').call(),seed=3)
            items = session.problem.items_by_split['practice']
            fitted,score = route_fit(session,items,[i.data['trigger'] for i in items],1,fit,'trigger',5)
            expected = session.tools(name,field='trigger',**({'layer':1} if fit=='logistic' else {}))
            self.assertEqual(fitted,expected)
            get('grid.route').call(session,fit=fit,layer=1,above=[{'tool':'head.scale','args':{'layer':1,'head':0,'factor':0.}}])
            self.assertTrue(session.closed)
            self.assertEqual(session.committed['route']['score']['tool'],score['tool'])
