"""The session task file describes its own problem and every command in it runs; next read harness/task_file.py."""
import json
from pathlib import Path
import re
import shlex
import tempfile
import unittest
from tests.framework_support import cli
from tests.problems.test_protected_cases import write_manifest


def start(directory, *args):
    result=cli('session','start','--out',directory,*args)
    assert result.returncode==0,result.stderr
    return result,(Path(directory)/'TASK.md').read_text()


def session(directory, *args):
    result=cli('session',args[0],directory,*args[1:])
    return result,(json.loads(result.stdout) if result.stdout.strip().startswith(('{','[')) else result.stdout)


class TaskFileTests(unittest.TestCase):
    def test_toy_task_carries_no_other_tasks_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            _,text=start(Path(tmp)/'s','--problem','toy.habit')
            for foreign in ('C1','C2','C3','C4','"opening":"keep"','Reply openings'):
                self.assertNotIn(foreign,text,foreign)
            self.assertIn('Cases: trigger, ordinary.',text)
            self.assertIn('"trigger": "practice items whose trigger is true are positive',text)
            self.assertIn('this problem declares no named openings',text)

    def test_task_explains_output_arguments_and_tools(self):
        with tempfile.TemporaryDirectory() as tmp:
            _,text=start(Path(tmp)/'s')
            for phrase in ('prints one JSON value on stdout','verdict table','inline JSON','path of a JSON file',
                           '--save-as NAME','ame session show DIR NAME','--reuse','## Routes'):
                self.assertIn(phrase,text)
            from agentic_model_editing.registry import get
            for name in ('probe.fit_mean_difference','steer.add_direction','read.logits'):
                summary=get(name).describe()['description'].splitlines()[0]
                self.assertIn('## '+name+'\n\n'+summary+'\n',text)
            self.assertIn('## confirm\n\nRun the sealed referee once',text)

    def test_every_example_command_in_the_task_file_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp)/'s'
            _,text=start(directory,'--budget','60')
            commands=re.findall(r'```sh\n(ame session [^\n]+)\n```',text)
            self.assertGreater(len(commands),20)
            route=next(c for c in commands if '"route"' in c)
            for command in [c for c in commands if ' confirm ' not in c+' ']+['ame session confirm DIR']:
                tokens=[directory if t=='DIR' else t for t in shlex.split(command)[2:]]
                result=cli('session',*tokens)
                self.assertEqual(result.returncode,0,command+'\n'+result.stdout+result.stderr)
            self.assertIn('"tool": "text.bow_score"',route)

    def test_pushback_style_problem_keeps_its_openings_and_targets(self):
        from agentic_model_editing import Session, PassMeter
        from agentic_model_editing.backends.fake import FakeSubject
        from agentic_model_editing.harness.task_file import write_task_file
        from tests.controllers.test_fix7 import OpeningsTests
        with tempfile.TemporaryDirectory() as tmp:
            problem=OpeningsTests().problem(tmp)
            write_task_file(Session(FakeSubject(meter=PassMeter(25)),problem),tmp,'stored.pushback')
            text=(Path(tmp)/'TASK.md').read_text()
            self.assertIn('"passage": "C2/C3/C4 positive, C1 negative"',text)
            self.assertIn('Use reply.prefix with {"opening":"'+sorted(problem.openings)[0]+'"}',text)


class SessionCommandTests(unittest.TestCase):
    def test_start_prints_the_real_task_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            result=cli('session','start','--out','work/s1',cwd=tmp)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertIn('task: work/s1/TASK.md',result.stdout)
            self.assertNotIn('DIR/TASK.md',result.stdout)

    def test_policy_and_json_accept_a_file_like_ame_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp)/'s'
            start(directory)
            policy=Path(tmp)/'policy.json';policy.write_text('[{"tool":"head.scale","args":{}}]')
            args=Path(tmp)/'args.json';args.write_text(json.dumps(dict(prompts=['signal B strength 2 habit'],tokens=['A','B'])))
            result,value=session(directory,'evaluate','--policy',policy)
            self.assertEqual(result.returncode,0,result.stderr)       # was: argument --policy: invalid loads value
            self.assertEqual(value['mean'],1.0)
            result,value=session(directory,'call','read.logits','--json',args)
            self.assertEqual(result.returncode,0,result.stderr)       # was: Expecting value: line 1 column 1
            self.assertEqual(set(value[0]),{'A','B'})
            result,_=session(directory,'commit','--policy',policy)
            self.assertEqual(result.returncode,0,result.stderr)
            for bad in (('evaluate','--policy','missing.json'),('call','read.logits','--json','{"prompts": '),
                        ('commit','--policy','not json')):
                result,_=session(directory,*bad)
                self.assertEqual(result.returncode,1)
                self.assertIn('expected JSON or a path to a JSON file',result.stderr)
                self.assertNotIn('usage:',result.stderr)
            run=cli('run','--policy','missing.json','--out',Path(tmp)/'run')
            self.assertIn('--policy: expected JSON or a path to a JSON file',run.stderr)

    def test_save_as_show_ref_and_reuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp)/'s'
            start(directory)
            items=session(directory,'items','--split','practice')[1]
            fit=dict(prompts=[i['prompt'] for i in items],labels=[int(i['data']['trigger']) for i in items],layer=0)
            result,value=session(directory,'call','probe.fit_mean_difference','--json',json.dumps(fit),'--save-as','probe')
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertEqual(value['$ref'],'probe')
            self.assertIn('threshold',value['summary'])
            stored=session(directory,'show','probe')[1]
            self.assertEqual(len(stored['vector']),12)
            self.assertEqual(session(directory,'show','other')[0].returncode,1)
            vector=session(directory,'call','read.mean_difference','--save-as','direction','--json',
                           json.dumps(dict(positive=['signal B strength 2 neutral'],negative=['signal B strength 2 habit'])))[1]
            self.assertEqual(vector['$ref'],'direction')
            route={'route':dict(score=dict(tool='probe.score',args=dict(vector=stored['vector'],layer=0)),threshold=stored['threshold'],
                               above=[dict(tool='steer.add_direction',args=dict(vector={'$ref':'direction'},layer=1,dose=4.))],below=[])}
            before=session(directory,'status')[1]['remaining']
            first=session(directory,'evaluate','--policy',json.dumps(route),'--reuse')
            self.assertEqual(first[0].returncode,0,first[0].stdout)
            spent=before-session(directory,'status')[1]['remaining']
            again=session(directory,'evaluate','--policy',json.dumps(route),'--reuse')
            self.assertEqual(again[1]['mean'],first[1]['mean'])
            self.assertEqual(session(directory,'status')[1]['remaining'],before-spent)      # reused: no new pass
            self.assertEqual(cli('agent','replay',directory).returncode,1)                  # no exit yet: not finished
            session(directory,'commit','--policy',json.dumps(route))
            self.assertEqual(cli('session','confirm',directory).returncode,0)
            replay=cli('agent','replay',directory)
            self.assertEqual(replay.returncode,0,replay.stderr)

    def test_problem_reply_names_remaining_passes_and_typos_get_a_suggestion(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp)/'s'
            start(directory)
            session(directory,'evaluate','--policy','[]')
            info=session(directory,'call','problem')[1]
            self.assertEqual((info['remaining_passes'],info['budget']),(24,24))
            result,value=session(directory,'call','head.scal')
            self.assertEqual(result.returncode,1)
            self.assertIn("unknown tool 'head.scal'; did you mean head.scale",value['error']['message'])

    def test_every_subcommand_and_flag_has_help(self):
        for command in (('agent',),('session',),('agent','run'),('agent','replay'),('session','start'),
                        ('session','call'),('session','evaluate'),('session','show')):
            text=cli(*command,'--help').stdout
            body=text.split('optional arguments:')[-1].split('options:')[-1]
            flags=re.findall(r'^  (--[a-z-]+)',body,re.M)
            for flag in flags:
                entry=re.search(r'^  '+re.escape(flag)+r'\b(.*(?:\n {10,}.*)*)',body,re.M).group(1)
                self.assertRegex(entry,r'[a-z]{3,} [a-z]',' '.join(command)+' '+flag+' lacks help')
            if len(command)==1:
                names=re.search(r'\{([a-z,]+)\}',text).group(1).split(',')
                for name in names:
                    self.assertRegex(text,r'\n    '+name+r' +\S',' '.join(command)+' '+name+' lacks help')
