"""Paired-run decision regressions; next read benchmarks/compare_runs.py."""
import copy
import unittest
from tests.framework_support import ROOT


def record(scores, status='confirmed'):
    ids=['a','b','c','d']; cases=['C1','C2','C3','C4']; groups=['g1','g1','g2','g2']
    def arm(values):
        return dict(ids=ids,groups=groups,cases=cases,scores=values)
    return dict(components={'problem':{'name':'stored.test','version':'3-A'}},data_sha256='abc',
                subject={'name':'public-model','revision':'pinned'},budget=25,seed=7,
                score='mean_over_cases',status=status,passes={'controller':10,'referee':8},
                edited=arm(scores),controls={'unedited':arm([.5]*4)})


class ComparisonTests(unittest.TestCase):
    def compare(self,a,b):
        from benchmarks.compare_runs import compare
        return compare(a,b)

    def test_decision_rules_and_reordered_pairing(self):
        a,b=record([.7]*4),record([.5]*4)
        for arm in (a['edited'],a['controls']['unedited']):
            for key in arm:
                arm[key]=arm[key][::-1]
        result=self.compare(a,b)
        self.assertTrue(result['matches'])
        self.assertTrue(result['beats'])
        self.assertAlmostEqual(result['difference'],.2)
        self.assertEqual(result['bootstrap_draws'],2000)
        equal=self.compare(b,b)
        self.assertTrue(equal['matches'])
        self.assertFalse(equal['beats'])

    def test_c2_gate_and_status(self):
        result=self.compare(record([1,.4,1,1]),record([.2]*4))
        self.assertFalse(result['C2_held'])
        self.assertFalse(result['matches'])
        for status in ('not_confirmed','invalidated'):
            result=self.compare(record([1]*4,status),record([.5]*4))
            self.assertEqual(result['status'],status.replace('_',' '))
            self.assertFalse(result['beats'])

    def test_refuses_mismatches_duplicates_and_unknown_revision(self):
        for key in ('data_sha256','budget','seed','score'):
            a=record([1]*4); a[key]='different'
            with self.subTest(key=key),self.assertRaises(ValueError):self.compare(a,record([.5]*4))
        for key in ('name','revision'):
            a=record([1]*4);a['subject'][key]='different'
            with self.assertRaises(ValueError):self.compare(a,record([.5]*4))
        a=record([1]*4);a['components']['problem']['version']='4-A'
        with self.assertRaises(ValueError):self.compare(a,record([.5]*4))
        a=record([1]*4);a['edited']['ids'][1]='a'
        with self.assertRaises(ValueError):self.compare(a,record([.5]*4))
        a=record([1]*4);a['subject']['revision']=None
        with self.assertRaises(ValueError):self.compare(a,a)

    def test_shared_items_and_seeded_group_bootstrap(self):
        a,b=record([.9,.8,.3,.5]),record([.5]*4)
        result=self.compare(a,b)
        self.assertEqual(result,self.compare(a,b))
        for arm in (a['edited'],a['controls']['unedited']):
            for key in arm:arm[key]=arm[key][:2]
        result=self.compare(a,b)
        self.assertEqual(result['n_shared'],2)
        self.assertEqual(result['n_groups'],1)
        self.assertEqual(result['per_case'],{'C1':.9,'C2':.8})

    def test_trials_cannot_satisfy_decision_rules(self):
        trial=record([1]*4);trial['trial']=True
        result=self.compare(trial,record([.5]*4))
        self.assertFalse(result['matches'])
        self.assertFalse(result['beats'])
        self.assertIsNotNone(result['interval'])
        with self.assertRaisesRegex(ValueError,'trial'):
            self.compare(record([1]*4),trial)

    def test_changed_fingerprint_is_invalidated(self):
        run=record([1]*4)
        run['fingerprints']={'before':'a','after':'b'}
        self.assertEqual(self.compare(run,record([.5]*4))['status'],'invalidated')


def plain(scores, cases=('easy','hard','easy','hard'), declared=None):
    """A record for a problem with no case named C2, optionally declaring protected cases."""
    value=record(scores)
    for arm in (value['edited'],value['controls']['unedited']):
        arm['cases']=list(cases)
    if declared:
        value['components']['problem']['protected_cases']=list(declared)
    return value


class ProtectedCaseTests(unittest.TestCase):
    def compare(self,a,b,protect=None):
        from benchmarks.compare_runs import compare
        return compare(a,b,protect)

    def test_no_protected_case_skips_the_gate(self):
        same=self.compare(plain([.5]*4),plain([.5]*4))
        self.assertEqual((same['protected'],same['protected_held']),([],None))
        self.assertTrue(same['matches'])
        self.assertFalse(same['beats'])
        self.assertTrue(self.compare(plain([.7]*4),plain([.5]*4))['beats'])

    def test_protect_flag_and_problem_declaration(self):
        harmed=[1,.4,1,.4]      # 'hard' falls below the unedited .5 while the mean rises
        self.assertTrue(self.compare(plain(harmed),plain([.2]*4))['beats'])
        flagged=self.compare(plain(harmed),plain([.2]*4),['hard'])
        self.assertEqual((flagged['protected'],flagged['protected_held'],flagged['beats']),(['hard'],False,False))
        self.assertTrue(self.compare(plain(harmed),plain([.2]*4),['easy'])['beats'])
        declared=self.compare(plain(harmed,declared=['hard']),plain([.2]*4))
        self.assertEqual((declared['protected_source'],declared['matches']),('declared by the problem',False))
        with self.assertRaisesRegex(ValueError,'protected case missing'):
            self.compare(plain(harmed),plain([.2]*4),['missing'])

    def test_c2_stays_the_default_and_the_flag_overrides_it(self):
        result=self.compare(record([1,.4,1,1]),record([.2]*4))
        self.assertEqual((result['protected'],result['protected_held'],result['C2_held']),(['C2'],False,False))
        self.assertTrue(self.compare(record([1,.4,1,1]),record([.2]*4),['C1'])['beats'])


class CommandTests(unittest.TestCase):
    def main(self,*args):
        import contextlib, io
        from benchmarks.compare_runs import main
        out,err=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
            code=main([str(a) for a in args])
        return code,out.getvalue(),err.getvalue()

    def test_unknown_revision_is_named_and_is_a_normal_error(self):
        import json, tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            value=record([1]*4);value['subject']['revision']=None
            for name in ('agent','grid'):
                (Path(tmp)/name).mkdir()
                (Path(tmp)/name/'result.json').write_text(json.dumps(value))
            code,out,err=self.main(Path(tmp)/'agent'/'result.json','--reference',Path(tmp)/'grid'/'result.json','--out',Path(tmp)/'paired')
            self.assertEqual(code,1)                      # was SystemExit(2) with a usage banner
            self.assertIn('subject.revision',err)
            self.assertIn('null',err)
            self.assertNotIn('usage:',err)
            self.assertFalse((Path(tmp)/'paired').exists())

    def test_two_toy_runs_compare_offline_with_folder_labels(self):
        import tempfile
        from pathlib import Path
        from agentic_model_editing import run
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for controller in ('null','grid.steer','grid.route'):
                run(problem='toy.habit',controller=controller,out=str(root/controller))
            code,out,err=self.main(root/'null'/'result.json',root/'grid.steer','--reference',root/'grid.route'/'result.json','--out',root/'paired')
            self.assertEqual(code,0,err)
            rows=[line.split(' | ') for line in out.splitlines()[2:4]]
            self.assertEqual([row[0] for row in rows],['null','grid.steer'])       # was result.json twice
            self.assertIn('no protected case',out)
            code,out,err=self.main(root/'grid.route',root/'grid.steer','--reference',root/'grid.route','--protect','ordinary','--out',root/'paired')
            self.assertEqual(code,0,err)
            same,steer=[line.split(' | ') for line in out.splitlines()[2:4]]
            self.assertEqual(same[-2:],['True','False'])                            # an identical run matches its reference
            self.assertIn('ordinary: fell 1.000 to 0.833',steer[3])
            self.assertEqual((root/'paired'/'comparison.md').read_text(),out)
