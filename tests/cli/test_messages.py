"""Messages a newcomer meets say what is wrong and what to do; next read cli.py and checks.py."""
import json
from pathlib import Path
import tempfile
import unittest
from tests.framework_support import cli
from tests.problems.test_protected_cases import rows, write_manifest

BROKEN_TOOL = '''from agentic_model_editing import tool

@tool("lab.broken", version="1-A", kind="edit", placebo_note="none: the edit is constant")
def broken(subject, layer: int = 1):
    """Fail when called, as a tool with a wrong idea of an argument does."""
    return subject.edit_residual(layer, "clamp_along", [1.0] + [0.0] * (subject.d_model - 1), value=3.0)
'''


class ManifestCheckTests(unittest.TestCase):
    def test_check_accepts_a_manifest_and_runs_the_problem_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=write_manifest(tmp,prompt_baselines={'plain':''},cases=['trigger','ordinary'])
            result=cli('check',path)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)        # was ModuleNotFoundError
            self.assertIn('PASS local.signals: ids, renderer, grader, gold replies, case labels and elicitors passed on every item',result.stdout)
            self.assertIn('WARN local.signals: confirm has 34 groups',result.stdout)
            missing=cli('check',Path(tmp)/'absent.json')
            self.assertEqual(missing.returncode,1)
            self.assertIn('no such problem file',missing.stderr)
            self.assertNotIn('ModuleNotFoundError',missing.stderr)

    def test_small_problem_messages_name_the_floor_and_the_way_out(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/'items.jsonl'
            source.write_text(''.join(json.dumps(row)+'\n' for row in rows(4)))
            made=cli('new','problem','local.small','--from-jsonl',source,'--dir',Path(tmp)/'data')
            self.assertEqual(made.returncode,0,made.stderr)
            self.assertIn('groups per split: practice 4, dev 4, confirm 4',made.stdout)
            self.assertIn('at least 30 confirm groups',made.stdout)
            self.assertIn('warning: confirm has 4 groups, below the referee floor of 30',made.stderr)
            self.assertIn('--limit',made.stderr)
            again=cli('new','problem','local.small','--from-jsonl',source,'--dir',Path(tmp)/'data')
            self.assertEqual(again.returncode,1)
            self.assertIn('data holds problem.json or split files; choose another --dir',again.stderr.replace(str(Path(tmp))+'/',''))
            checked=cli('check',Path(tmp)/'data/problem.json')
            self.assertEqual(checked.returncode,1)
            fail=next(line for line in checked.stdout.splitlines() if line.startswith('FAIL'))
            self.assertTrue(fail.startswith('FAIL local.small: too few groups: 4 < 30'),fail)
            self.assertIn('--limit',fail)
            ran=cli('run','--problem-file',Path(tmp)/'data/problem.json','--controller','null','--out',Path(tmp)/'run')
            self.assertEqual(ran.returncode,1)
            self.assertIn('too few groups: 4 < 30',ran.stderr)
            self.assertIn('--limit N',ran.stderr)
            big=cli('new','problem','local.big','--from-jsonl',source,'--dir',Path(tmp)/'big')
            self.assertNotIn('warning',cli('new','problem','local.ok','--from-jsonl',self.large(tmp),'--dir',Path(tmp)/'ok').stderr)
            self.assertEqual(big.returncode,0)

    def large(self,tmp):
        source=Path(tmp)/'large.jsonl'
        source.write_text(''.join(json.dumps(row)+'\n' for row in rows(30)))
        return source


class CheckerMessageTests(unittest.TestCase):
    def test_fail_lines_read_forwards(self):
        from agentic_model_editing.checks import Report
        report=Report('x')
        report.add(False,'push/pop must restore values; repair undo if changed')
        report.add(False,'same seed must reproduce the verdict')
        report.fail('ValueError: boom','fix x at its definition')
        report.add(True,'declared 0 passes; measured 0; update cost')
        self.assertEqual([c['message'] for c in report.checks],
                         ['did not hold: push/pop must restore values; repair undo if changed',
                          'did not hold: same seed must reproduce the verdict; fix the component and rerun',
                          'ValueError: boom; fix x at its definition','declared 0 passes'])
        for check in report.checks:
            self.assertNotIn('expected',check['message'])
            self.assertNotIn('got failed expectation',check['message'])

    def test_tool_error_is_stated_first_and_a_bad_plugin_is_printed_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            plugin=Path(tmp)/'broken_tool.py'
            plugin.write_text(BROKEN_TOOL)
            result=cli('check',plugin)
            self.assertEqual(result.returncode,1)
            fail=next(line for line in result.stdout.splitlines() if line.startswith('FAIL'))
            self.assertEqual(fail,'FAIL lab.broken: ValueError: clamp_along needs value=[lo, hi] with lo <= hi; '
                                  'fix lab.broken at its definition and rerun the checker')
            plugin.write_text(BROKEN_TOOL.replace('layer: int = 1','layer = 1'))
            result=cli('check',plugin)
            self.assertEqual(result.returncode,1)
            self.assertEqual(result.stderr.count("needs a type annotation"),1,result.stderr)    # was error: then warning:
            self.assertTrue(result.stderr.startswith('error: '))
            other=cli('list','--plugin',plugin)
            self.assertEqual(other.stderr.count('warning: '),1,other.stderr)                   # still warned elsewhere

    def test_grader_lines_name_the_case_and_keep_their_count(self):
        from agentic_model_editing.checks import check_grader
        messages=[c['message'] for c in check_grader('exact_match').checks]
        self.assertEqual(len(messages),32)                  # the count behind published check totals
        self.assertEqual(len(set(messages)),32)             # was two sentences, sixteen times each
        self.assertIn('grade is finite and in [0, 1] (an empty reply, finished)',messages)
        self.assertIn('grade is deterministic (a contradiction, cut off at the token limit)',messages)


class CommandMessageTests(unittest.TestCase):
    def test_resume_mismatch_names_the_key_and_the_way_out(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'run'
            self.assertEqual(cli('run','--controller','grid.route','--out',out).returncode,0)
            other=cli('run','--controller','grid.steer','--out',out)
            self.assertEqual(other.returncode,1)
            self.assertIn('resume mismatch: config.controller.name differs',other.stderr)
            self.assertIn('use a new --out or --force',other.stderr)
            seed=cli('run','--controller','grid.route','--seed','1','--out',out)
            self.assertIn('resume mismatch: seed differs',seed.stderr)
            self.assertEqual(cli('run','--controller','grid.steer','--out',out,'--force').returncode,0)

    def test_describe_example_works_when_copied(self):
        from agentic_model_editing.policy import validate_policy
        for name in ('steer.add_direction','steer.project_out','decode.bias_tokens','head.scale'):
            line=cli('describe',name).stdout.splitlines()[-1]
            self.assertTrue(line.startswith('example: '),line)
            step=json.loads(line[len('example: '):])            # was the display form, with … inside vectors
            self.assertEqual(validate_policy([step]),[step])     # was: required argument missing; supply vector
        with tempfile.TemporaryDirectory() as tmp:
            step=cli('describe','steer.add_direction').stdout.splitlines()[-1][len('example: '):]
            ran=cli('run','--policy','['+step+']','--limit','2','--out',Path(tmp)/'run')
            self.assertEqual(ran.returncode,0,ran.stderr)
        controller=json.loads(cli('describe','fixed').stdout.splitlines()[-1][len('example: '):])
        self.assertEqual(controller,{'controller':{'name':'fixed','args':{'policy':[]}}})

    def test_doctor_reports_the_environment_and_a_missing_folder(self):
        import platform
        result=cli('doctor')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('Python: '+platform.python_version(),result.stdout)
        self.assertIn('hf backend libraries: ',result.stdout)
        for name in ('torch','transformers'):
            self.assertIn(name,result.stdout)
        self.assertIn('Plugins: none loaded',result.stdout)
        with tempfile.TemporaryDirectory() as tmp:
            plugin=Path(tmp)/'my_tool.py'
            self.assertEqual(cli('new','tool','my.tool','--dir',tmp).returncode,0)
            loaded=cli('doctor','--plugin',plugin)
            self.assertIn("['my.tool']",loaded.stdout)
            self.assertNotIn('none loaded',loaded.stdout)
            missing=cli('doctor','--model',Path(tmp)/'no-model-here')
            self.assertEqual(missing.returncode,1)
            self.assertEqual(missing.stderr.strip(),'error: no such folder: '+str(Path(tmp)/'no-model-here'))
            self.assertNotIn('path-sha256',missing.stdout+missing.stderr)

    def test_doctor_install_hint_is_the_clone_form(self):
        from agentic_model_editing.doctor import environment_lines
        lines=environment_lines({'torch':'unavailable','transformers':'4.0','tokenizers':'unavailable'},False)
        self.assertEqual(lines[1],"hf backend libraries: transformers 4.0; not installed: torch, tokenizers "
                                  "(from a clone of this repository: pip install -e '.[hf]')")
        self.assertNotIn('agentic-model-editing[hf]','\n'.join(lines))          # no package index carries that name
        self.assertNotIn('pip install',environment_lines({'torch':'2.0'},False)[1])

    def test_referee_arguments_on_the_command_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            result=cli('run','--controller','null','-R','min_groups=40','--json','--out',Path(tmp)/'run')
            self.assertEqual(result.returncode,0,result.stderr)          # was: unrecognized arguments: -R
            record=json.loads(result.stdout)
            self.assertEqual(record['verdict']['min_groups'],40)
            self.assertEqual(record['config']['referee'],{'name':'paired.three_number','args':{'min_groups':40,'seed':0,'score':'mean'}})
            self.assertIn('-R key=value',cli('run','--help').stdout)
