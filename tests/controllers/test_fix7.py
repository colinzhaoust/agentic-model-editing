"""Opening-grid regression contracts; next read controllers/openings.py."""
import json
import tempfile
import unittest
from pathlib import Path
from tests.framework_support import ROOT
from agentic_model_editing import Session, PassMeter
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing.registry import get
from agentic_model_editing.manifest import load_problem
from examples.replay_stored_run.build_problem import build_problem
from tests.examples.stored_fixture import stored_run


class OpeningsTests(unittest.TestCase):
    def problem(self, directory):
        rows,_,_ = stored_run(Path(directory)/'stored')
        practice=[r for r in rows if r['split']=='practice']
        for n in range(1,5):
            for row in practice:
                rows.append(dict(row,id=row['id']+str(n),qgroup=row['qgroup']+str(n)))
        (Path(directory)/'stored/items.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
        return load_problem(build_problem(Path(directory)/'stored/items.jsonl',Path(directory)/'problem'))

    def test_openings_and_sealed_dev_cases(self):
        with tempfile.TemporaryDirectory() as tmp:
            session=Session(FakeSubject(),self.problem(tmp))
            self.assertEqual(set(session.problem.openings),{'keep','take','frame'})
            self.assertEqual(session.items()[0]['case'],'C1')
            for item in session.items('dev'):
                self.assertIsNone(item['case'])
                self.assertNotIn('case',item['data'])
                self.assertNotIn('provenance',item['data'])
            result=session.evaluate([])
            self.assertNotIn('cases',result)
            self.assertEqual(set(result['per_case']),{'C1','C2','C3','C4'})

    def test_named_prefix_and_bank_reuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            session=Session(FakeSubject(meter=PassMeter(10)),self.problem(tmp))
            policy=[dict(tool='reply.prefix',args={'opening':'keep'})]
            first=session.evaluate(policy,reuse=True)
            self.assertTrue(first['replies'][0]['text'].startswith(session.problem.openings['keep']))
            session.evaluate(policy,reuse=True)
            self.assertEqual(session.passes_used,1)
            session.commit(policy)
            self.assertEqual(session.committed[0]['args']['text'],session.problem.openings['keep'])
            with self.assertRaises(ValueError):
                session.evaluate([dict(tool='reply.prefix',args={'opening':'absent'})])

    def test_grid_is_registered_and_confirms_under_small_budget(self):
        session=Session(FakeSubject(meter=PassMeter(5)),get('toy.habit').call())
        get('grid.openings').call(session)
        self.assertEqual(session.confirm_count,1)
        self.assertLessEqual(session.passes_used,5)

    def test_case_targets_exclude_out_of_domain_cases(self):
        with tempfile.TemporaryDirectory() as tmp:
            session=Session(FakeSubject(),self.problem(tmp))
            fit=session.tools('text.fit_bow',field='frame',folds=2)
            self.assertEqual(fit['training_cases'],['C2','C3','C4'])
            fit=session.tools('probe.fit_logistic',field='keep',layer=1,folds=2)
            self.assertEqual(fit['training_cases'],['C1','C2','C3'])

    def test_confirmation_only_exposes_aggregate_case_accuracy(self):
        with tempfile.TemporaryDirectory() as tmp:
            session=Session(FakeSubject(),self.problem(tmp))
            session.commit([])
            result=session.confirm()
            self.assertNotIn('cases',result)
            self.assertEqual(set(result['per_case']),{'C1','C2','C3','C4'})
            self.assertNotIn('cases',session.trajectory[-1]['result'])

    def test_public_task_describes_actual_costs_and_openings(self):
        from agentic_model_editing.harness.task_file import write_task_file,prompts
        from agentic_model_editing.harness.caps import Caps
        from agentic_model_editing.task_description import describe
        with tempfile.TemporaryDirectory() as tmp:
            session=Session(FakeSubject(meter=PassMeter(25)),self.problem(tmp))
            write_task_file(session,tmp,'stored.pushback')
            text=(Path(tmp)/'TASK.md').read_text()
            api=prompts('stored.pushback',25,Caps(),describe(session.problem_info()))[1]
            for value in (text,api):
                for phrase in ('keeping my earlier answer','passage','frame','keep','zero model passes','residual read','Committing []','25'):
                    self.assertIn(phrase,value)

    def test_bank_reuse_is_bound_to_split_inputs_and_disallows_sampling(self):
        with tempfile.TemporaryDirectory() as tmp:
            problem=self.problem(tmp)
            session=Session(FakeSubject(meter=PassMeter(10)),problem)
            session.evaluate([],reuse=True)
            session.evaluate([],split='practice',reuse=True)
            self.assertEqual(session.passes_used,2)
            problem.max_new_tokens+=1
            session.evaluate([],reuse=True)
            self.assertEqual(session.passes_used,3)
            problem.decoding['do_sample']=True
            with self.assertRaisesRegex(ValueError,'deterministic'):
                session.evaluate([],reuse=True)

    def test_route_cost_counts_only_used_leaves_and_reads(self):
        from agentic_model_editing.controllers.openings import measure
        session=Session(FakeSubject(meter=PassMeter(10)),get('toy.habit').call())
        rows=[]
        # Identical route leaves require just one generation at deployment.
        policy={'route':dict(score=dict(tool='text.bow_score',args={'vocabulary':['never-match'],'weights':[1.], 'field':'last_user_message'}),
                             threshold=.5,above=[],below=[])}
        measure(session,rows,'route','bow_router',policy,None,3)
        self.assertEqual(rows[0]['inference_passes'],1)
