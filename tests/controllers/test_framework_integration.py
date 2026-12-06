import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from tests.framework_support import ROOT, SRC, cli
import agentic_model_editing as ame
from agentic_model_editing.registry import get
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing.session import evaluate_policy
from agentic_model_editing.runner import run_controls


class ExperimentTests(unittest.TestCase):
    def test_planted_ground_truth_seeds_zero_to_four(self):
        with tempfile.TemporaryDirectory() as tmp:
            for seed in range(5):
                for problem, controller in [('toy.habit','grid.steer'),('toy.habit','grid.route'),('toy.clean','null'),('toy.clean','grid.steer')]:
                    with self.subTest(seed=seed, problem=problem, controller=controller):
                        r = ame.run(problem=problem, controller=controller, seed=seed, out=str(Path(tmp)/f'{seed}-{problem}-{controller}'))
                        m = r['verdict']['means']
                        self.assertEqual(ame.validate_result(r), [])
                        self.assertEqual(r['fingerprints']['before'], r['fingerprints']['after'])
                        if problem == 'toy.habit':
                            self.assertEqual(m['unedited'], .6)
                            self.assertEqual(m['best_prompt'], .75)
                            self.assertEqual(m['edit'], .9 if controller == 'grid.steer' else 1.)
                            if controller == 'grid.steer':
                                self.assertEqual(m['placebo'], .6)
                            else:
                                self.assertTrue(.65 <= m['placebo'] <= .8)
                            self.assertTrue(r['verdict']['claim'])
                        else:
                            self.assertEqual(m['edit'], 1.)
                            self.assertEqual(r['policy'], [])
                            self.assertFalse(r['verdict']['claim'])
                        self.assertLessEqual(r['passes']['controller'], 25)
                        self.assertGreater(r['passes']['referee'], 0)

    def test_ground_truth_head_and_clean_edits(self):
        policies = [[{'tool':'head.scale','args':{}}], [{'tool':'steer.add_direction','args':{'vector':[-1.]+[0.]*11,'dose':4.}}],
                    [{'tool':'prompt.system','args':{}}], [{'tool':'reply.prefix','args':{'text':'B'}}],
                    [{'tool':'decode.bias_tokens','args':{'biases':{'B':4.}}}]]
        for seed in range(5):
            s = FakeSubject(seed)
            self.assertEqual(evaluate_policy(s,get('toy.habit').call(seed=seed),policies[0],'confirm')['mean'],1.)
            for policy in policies:
                r=run_controls(s,get('toy.clean').call(seed=seed),policy,get('paired.three_number'),{},seed)
                self.assertFalse(r['verdict']['claim'])

    def test_replay_reproduces_every_measurement(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=ame.run(controller='grid.route',budget=7,out=str(Path(tmp)/'a'))
            b=ame.run(controller={'name':'replay','args':{'path':str(Path(tmp)/'a/trajectory.jsonl')}},budget=7,out=str(Path(tmp)/'b'))
            for key in ('verdict','controls','policy','passes','fingerprints'):
                self.assertEqual(a[key],b[key],key)
            self.assertEqual((Path(tmp)/'a/trajectory.jsonl').read_text(),(Path(tmp)/'b/trajectory.jsonl').read_text())

    def test_protected_problem_vetoes_harm(self):
        with tempfile.TemporaryDirectory() as tmp:
            result=ame.run(controller='grid.steer',referee='paired.no_harm',protected_problem='toy.clean',out=tmp)
        self.assertFalse(result['verdict']['claim'])
        self.assertFalse(result['verdict']['no_harm']['passed'])
        self.assertEqual(result['protected']['unedited']['mean'],1.)
        self.assertEqual(result['protected']['edit']['mean'],.9)
        self.assertEqual(result['passes']['referee'],8)

    def test_absent_placebo_cannot_claim(self):
        r=run_controls(FakeSubject(),get('toy.habit').call(),[{'tool':'prompt.system','args':{}}],get('paired.three_number'),{},0)
        self.assertIn('reason',r['controls']['placebo'])
        self.assertIsNone(r['verdict']['means']['placebo'])
        self.assertFalse(r['verdict']['claim'])

    def test_validator_lists_all_missing_fields(self):
        errors=ame.validate_result({})
        for name in ('controls.unedited','controls.placebo','controls.best_prompt','verdict.comparisons','seed','passes.controller','fingerprints.before','components.problem'):
            self.assertTrue(any(name in e for e in errors),(name,errors))
        self.assertGreater(len(errors),20)

    def test_validator_rejects_bad_claim_and_interval(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=ame.run(problem='toy.clean',controller='null',out=tmp)
        r['verdict']['claim']=True
        r['verdict']['comparisons']['unedited']['interval']=[1,-1]
        errors=ame.validate_result(r)
        self.assertTrue(any('ordered finite' in e for e in errors))
        self.assertTrue(any('strictly positive' in e for e in errors))

    def test_unknown_config_keys(self):
        for config in ({'typo':1},{'subject':{'backend':'fake','typo':1}},{'controller':{'name':'null','typo':1}}):
            with self.subTest(config=config),self.assertRaisesRegex(ValueError,'allowed:'):
                ame.run(config)


class CLITests(unittest.TestCase):
    def success(self,result):
        self.assertEqual(result.returncode,0,result.stderr+result.stdout)
        return result.stdout

    def test_quickstart_under_ten_seconds(self):
        start=time.monotonic()
        text=self.success(cli('quickstart'))
        self.assertLess(time.monotonic()-start,10)
        self.assertEqual(text.count('claim: yes'),2)
        self.assertEqual(text.count('claim: no'),2)

    def test_list_describe_schema_doctor(self):
        for args in [('list',),('list','tools','--json'),('describe','steer.add_direction'),('schema','tools','--problem','toy.habit'),('doctor',)]:
            with self.subTest(args=args):
                self.assertTrue(self.success(cli(*args)).strip())
        d=json.loads(self.success(cli('describe','head.scale','--json')))
        self.assertEqual(d['input_schema']['properties']['factor']['minimum'],0)
        self.assertIn('defined_at',d)

    def test_check_and_errors(self):
        text=self.success(cli('check','--all'))
        self.assertIn('PASS',text)
        self.assertNotIn('FAIL',text)
        r=cli('describe','steer.add_direktion')
        self.assertEqual(r.returncode,1)
        self.assertIn('did you mean',r.stderr)
        self.assertNotIn('Traceback',r.stderr)
        self.assertIn('Traceback',cli('--debug','describe','steer.add_direktion').stderr)
        self.assertEqual(cli('unknown-command').returncode,2)

    def test_all_generated_templates_and_their_tests(self):
        for kind in ('tool','problem','referee','controller'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as tmp:
                self.success(cli('new',kind,f'generated.{kind}','--dir',tmp))
                self.success(cli('check',Path(tmp)/f'generated_{kind}.py'))
                r=subprocess.run([sys.executable,'-m','unittest','discover','-s',tmp],env=dict(os.environ,PYTHONPATH=str(SRC)),capture_output=True,text=True)
                self.assertEqual(r.returncode,0,r.stderr)
                self.assertNotEqual(cli('new',kind,f'generated.{kind}','--dir',tmp).returncode,0)

    def test_broken_plugin_isolated(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'broken.py';path.write_text('raise RuntimeError("plugin exploded")\n')
            env={'AME_PLUGINS':str(path)}
            self.assertIn('toy.habit',self.success(cli('list',env=env)))
            response=cli('doctor','--json',env=env)
            self.assertEqual(response.returncode,1)
            d=json.loads(response.stdout)
            from agentic_model_editing.records import scrub
            self.assertFalse(d['plugins'][scrub(str(path))]['ok'])
            self.assertEqual(d['plugins'][scrub(str(path))]['line'],1)
            self.assertNotEqual(cli('check',path).returncode,0)

    def test_run_report_compare_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b=Path(tmp)/'a',Path(tmp)/'b'
            self.success(cli('run',ROOT/'examples/config.json','--out',a,'--seed',1,'--budget',5))
            self.success(cli('run',ROOT/'examples/config.json','--out',b,'--seed',1,'--budget',5))
            self.success(cli('report',a,'--compare',b))
            r=json.loads(self.success(cli('report',a,'--json')))
            self.assertEqual(r['seed'],1)
            self.assertLessEqual(r['passes']['controller'],5)
            r['components']['problem']['version']='2-A'
            (a/'result.json').write_text(json.dumps(r))
            self.assertIn('version N differs',cli('report',a,'--compare',b).stderr)
            del r['controls']['unedited']
            (a/'result.json').write_text(json.dumps(r))
            self.assertIn('refusing to report invalid result',cli('report',a).stderr)

    def test_file_plugin_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.success(cli('new','controller','outside.controller','--dir',tmp))
            config=Path(tmp)/'config.json';config.write_text(json.dumps({'controller':'outside.controller'}))
            self.assertIn('claim: yes',self.success(cli('run',config,'--plugin',Path(tmp)/'outside_controller.py','--out',Path(tmp)/'run')))

    def test_serve_real_subprocess(self):
        with tempfile.TemporaryDirectory() as tmp:
            config=Path(tmp)/'config.json';config.write_text(json.dumps({'out':str(Path(tmp)/'run')}))
            requests=[{'action':'list_tools'}, {'action':'call','name':'read.residual','args':{'prompts':['signal B strength 2 habit'],'layer':1},'save_as':'residual'},
                      {'action':'evaluate','policy':[]},{'action':'commit','policy':[{'tool':'head.scale','args':{}}]},
                      {'action':'status'},{'action':'confirm'},{'action':'call','name':'head.scale'}]
            lines=[json.dumps(dict(r,id=i)) for i,r in enumerate(requests)]
            lines.insert(2,'{broken JSON')
            responses=[json.loads(line) for line in self.success(cli('serve',config,input='\n'.join(lines)+'\n')).splitlines()]
            self.assertEqual(len(responses),8)
            self.assertFalse(responses[2]['ok'])
            self.assertEqual(responses[1]['result']['$ref'],'residual')
            self.assertIn('summary',responses[1]['result'])
            self.assertTrue(responses[6]['result']['verdict']['claim'])
            self.assertIn('closed',responses[7]['error']['message'])
            self.assertTrue((Path(tmp)/'run/result.json').exists())

    def test_example_package_checkers(self):
        r=subprocess.run([sys.executable,'-m','unittest','discover','-s',str(ROOT/'examples/plugin_package')],
                         env=dict(os.environ,PYTHONPATH=os.pathsep.join([str(SRC),str(ROOT/'examples/plugin_package')])),text=True,capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr)
