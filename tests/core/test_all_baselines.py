"""The optional report of every prompt baseline on the sealed questions; next read runner.py."""
import json
import tempfile
import unittest
from pathlib import Path
from tests.framework_support import cli
from agentic_model_editing import run, validate_result
from agentic_model_editing.runner import ALL_BASELINES_NOTE

STEP = [{'tool': 'head.scale', 'args': {}}]
VOLATILE = ('utc_time',)


def stable(record):
    """The record without its time stamp and its output folder, which differ between any two runs."""
    kept = {key: value for key, value in record.items() if key not in VOLATILE}
    kept['config'] = {key: value for key, value in record['config'].items() if key != 'out'}
    return kept


class AllBaselinesTests(unittest.TestCase):
    def test_off_by_default_and_the_standard_record_is_unchanged_by_the_option(self):
        with tempfile.TemporaryDirectory() as tmp:
            plain = run(controller={'name': 'fixed', 'args': {'policy': STEP}}, out=str(Path(tmp) / 'plain'))
            again = run(controller={'name': 'fixed', 'args': {'policy': STEP}}, out=str(Path(tmp) / 'again'))
            full = run(controller={'name': 'fixed', 'args': {'policy': STEP}}, out=str(Path(tmp) / 'full'), all_baselines=True)
            written = json.loads((Path(tmp) / 'plain' / 'result.json').read_text())
        self.assertNotIn('all_baselines', plain)
        self.assertNotIn('all_baselines', plain['config'])
        self.assertNotIn('all_baselines', json.dumps(written))                   # the option leaves no trace when it is off
        self.assertEqual(json.dumps(stable(plain), sort_keys=True), json.dumps(stable(again), sort_keys=True))
        self.assertTrue(full['config']['all_baselines'])
        for key in ('verdict', 'controls', 'edited', 'policy', 'status', 'data_sha256', 'fingerprints'):
            self.assertEqual(full[key], plain[key], key)                         # the claim and its arms do not move
        self.assertEqual(full['passes']['referee'], plain['passes']['referee'] + 1)      # one more sealed arm: the baseline not chosen
        self.assertEqual(full['passes']['referee_receipts'][:plain['passes']['referee']], plain['passes']['referee_receipts'])
        self.assertEqual(validate_result(full), [])

    def test_every_baseline_gets_mean_n_and_the_referee_interval(self):
        from agentic_model_editing.stats import paired_interval
        with tempfile.TemporaryDirectory() as tmp:
            record = run(controller={'name': 'fixed', 'args': {'policy': STEP}}, out=tmp, all_baselines=True, seed=3)
        block = record['all_baselines']
        self.assertEqual((block['note'], block['split']), (ALL_BASELINES_NOTE, 'confirm'))
        self.assertIn('Not part of the claim', block['note'])
        rows = block['baselines']
        self.assertEqual(list(rows), ['focus', 'plain'])
        self.assertEqual({name: row['chosen_on_dev'] for name, row in rows.items()}, {'focus': True, 'plain': False})
        chosen, comparison = rows['focus'], record['verdict']['comparisons']['best_prompt']
        self.assertEqual((chosen['mean'], chosen['n']), (record['verdict']['means']['best_prompt'], 200))
        self.assertEqual((chosen['difference'], chosen['interval']), (comparison['difference'], comparison['interval']))
        plain = rows['plain']                                                    # the empty system text is the unedited model
        self.assertEqual((plain['mean'], plain['n']), (record['verdict']['means']['unedited'], 200))
        self.assertEqual(plain['interval'], record['verdict']['comparisons']['unedited']['interval'])
        self.assertEqual(plain['interval'], paired_interval(record['edited']['scores'], record['controls']['unedited']['scores'],
                                                           record['edited']['groups'], 3, cases=record['edited']['cases'], mode='mean'))
        self.assertEqual(set(plain), {'mean', 'n', 'dev_mean', 'chosen_on_dev', 'difference', 'interval'})
        self.assertGreater(chosen['dev_mean'], plain['dev_mean'])

    def test_the_extra_arms_are_cached_and_a_rerun_reuses_them(self):
        from agentic_model_editing.backends.fake import FakeSubject
        from agentic_model_editing.registry import get
        from agentic_model_editing.runner import run_controls
        from agentic_model_editing.subject import PassMeter
        problem, referee = get('toy.habit').call(), get('paired.three_number')
        with tempfile.TemporaryDirectory() as tmp:
            first = run_controls(FakeSubject(), problem, STEP, referee, {}, 0, out=tmp)
            standard = sorted(path.name for path in Path(tmp).glob('arm-*.json'))
            full = run_controls(FakeSubject(), problem, STEP, referee, {}, 0, out=tmp, all_baselines=True)
            files = sorted(path.name for path in Path(tmp).glob('arm-*.json'))
            self.assertEqual(len(files), len(standard) + 1)
            self.assertTrue(set(standard) <= set(files))                         # the standard arms keep their files
            self.assertEqual({key: full[key] for key in first}, first)

            class NoGeneration(FakeSubject):
                def generate(self, *args, **kwargs):
                    raise AssertionError('a finished arm was generated again')
            subject = NoGeneration(meter=PassMeter())
            self.assertEqual(run_controls(subject, problem, STEP, referee, {}, 0, out=tmp, all_baselines=True), full)
            self.assertEqual(subject.meter.used, 7)                              # receipts are charged back from the files

    def test_no_baselines_and_an_unconfirmed_run(self):
        from agentic_model_editing.backends.fake import FakeSubject
        from agentic_model_editing.registry import get
        from agentic_model_editing.runner import run_controls
        problem = get('toy.habit').call()
        problem.elicitors, problem.elicitors_note = {}, 'no prompt baseline available'
        result = run_controls(FakeSubject(), problem, STEP, get('paired.three_number'), {}, 0, all_baselines=True)
        self.assertEqual(result['all_baselines']['baselines'], {})
        self.assertFalse(result['verdict']['claim'])

    def test_command_line_flag_heading_and_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'run'
            ran = cli('run', '--policy', json.dumps(STEP), '--all-baselines', '--out', out)
            self.assertEqual(ran.returncode, 0, ran.stderr)
            lines = ran.stdout.splitlines()
            at = lines.index('Every prompt baseline on the sealed questions (not part of the claim):')
            self.assertTrue(lines[at - 2].startswith('claim: yes'))              # after the verdict, set apart by a blank line
            self.assertEqual(lines[at - 1], '')
            self.assertEqual(lines[at + 1:at + 4], ['baseline     score   edit - baseline [95% interval]',
                                                    'focus        0.750   +0.250 [+0.175, +0.330]   chosen on dev',
                                                    'plain        0.600   +0.400 [+0.300, +0.490]'])
            report = cli('report', out)
            self.assertIn('Every prompt baseline on the sealed questions (not part of the claim):', report.stdout)
            plain = cli('run', '--policy', json.dumps(STEP), '--out', Path(tmp) / 'plain')
            self.assertNotIn('Every prompt baseline', plain.stdout)
            self.assertEqual(plain.stdout.splitlines()[:10], lines[:10])         # the verdict block is the same text
            self.assertEqual(plain.stdout.splitlines()[10], 'claim: yes | passes: controller 0, referee 6')
            self.assertEqual(lines[10], 'claim: yes | passes: controller 0, referee 7')
            config = Path(tmp) / 'config.json'
            config.write_text(json.dumps({'controller': {'name': 'fixed', 'args': {'policy': STEP}}, 'all_baselines': True}))
            self.assertIn('Every prompt baseline', cli('run', config, '--out', Path(tmp) / 'from-config').stdout)
            config.write_text(json.dumps({'all_baselines': 'yes'}))
            refused = cli('run', config, '--out', Path(tmp) / 'refused')
            self.assertEqual(refused.returncode, 1)
            self.assertIn('all_baselines must be boolean', refused.stderr)
            self.assertIn('--all-baselines', cli('run', '--help').stdout)

    def test_batch_size_reaches_the_hf_subject_settings(self):
        from agentic_model_editing.cli import command_config, parser
        args = parser().parse_args(['run', '--model', 'hf:some-model', '--batch-size', '2'])
        self.assertEqual(command_config(args)['subject'], {'backend': 'hf', 'model': 'some-model', 'batch_size': 2})
        args = parser().parse_args(['run', '--model', 'hf:some-model', '-S', 'batch_size=4'])
        self.assertEqual(command_config(args)['subject']['batch_size'], 4)
        self.assertNotIn('batch_size', command_config(parser().parse_args(['run']))['subject'])
        from agentic_model_editing.registry import backend_spec
        with self.assertRaisesRegex(ValueError, 'subject.hf.batch_size: must be >= 1|expected integer'):
            backend_spec({'backend': 'hf', 'model': 'm', 'batch_size': 1.5})
        with tempfile.TemporaryDirectory() as tmp:
            refused = cli('run', '--batch-size', '2', '--out', Path(tmp) / 'run')      # the toy model has no batches
            self.assertEqual(refused.returncode, 1)
            self.assertIn("unknown arguments ['batch_size']", refused.stderr)


if __name__ == '__main__':
    unittest.main()
