"""Benchmark records keep losses, refusals and provenance; next read run_builtins.py."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from tests.examples.test_build_problem import stored_rows
from agentic_model_editing.records import require_portable


class BenchmarkTests(unittest.TestCase):
    def test_runner_and_table_include_all_controls_and_trial_refusal(self):
        from examples.replay_stored_run.build_problem import build_problem
        from benchmarks.run_builtins import main
        from scripts.generate_benchmarks import render
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); source = root/'items.jsonl'
            source.write_text(''.join(json.dumps(row)+'\n' for row in stored_rows()))
            manifest = build_problem(source, root/'data')
            policy = root/'policy.json'; policy.write_text('[]')
            args = ['--problem-file', str(manifest), '--model', 'fake', '--model-name', 'synthetic-test',
                    '--seeds','7','11','--limit','1','--controllers','null,grid.steer,grid.route,fixed:'+str(policy), '--out',str(root/'out')]
            self.assertEqual(main(args), 0)
            records = sorted((root/'out/results/benchmarks').glob('*.json'))
            self.assertEqual(len(records), 8)
            for path in records:
                row = json.loads(path.read_text()); require_portable(row)
                self.assertFalse(row['verdict']['claim'])
                self.assertTrue(any('trial' in x for x in row['verdict']['claim_refused']))
                self.assertIn('best_prompt', row['controls'])
                self.assertLessEqual(row['passes']['controller'], 25)
                self.assertIn('code_version', row)
                self.assertIn(json.loads(manifest.read_text())['grader'], row['components_exercised'])
                self.assertEqual([n for n in row['components_exercised'] if n in ('answer_line_alias', 'contains_alias', 'exact_match', 'math.final_number')], [json.loads(manifest.read_text())['grader']])
                if row['benchmark']['controller'] in ('grid.steer', 'grid.route'):
                    self.assertIn('read.mean_difference', row['components_exercised'])
                if row['benchmark']['controller'] == 'grid.route':
                    self.assertIn('probe.fit_mean_difference', row['components_exercised'])
            row = json.loads(records[0].read_text())
            row['verdict']['comparisons']['unedited'] = dict(difference=-.25, interval=[-.4,-.1])
            row['verdict']['claim'] = False
            row['verdict']['claim_refused'] = ['synthetic loss']
            records[0].write_text(json.dumps(row))
            table = render(root/'out/results/benchmarks')
            self.assertIn('-0.250 [-0.400, -0.100]', table)
            self.assertIn('synthetic loss', table)
            self.assertIn('n=4', table)
            self.assertIn('best prompt', table)
            self.assertIn('grid.steer', table)
            from agentic_model_editing.catalogue import benchmark_numbers
            self.assertIn('grid.steer', benchmark_numbers('grid.steer', root/'out/results/benchmarks'))
            self.assertNotIn('synthetic-test', benchmark_numbers('head.scale', root/'out/results/benchmarks'))

    def test_execution_failure_keeps_a_refusal_row(self):
        from benchmarks.run_builtins import one_run
        from agentic_model_editing.benchmark_records import record_row
        config = dict(problem='toy.habit', subject={'backend':'missing.backend','model_name':'synthetic-error'},
                      controller={'name':'null','args':{}}, seed=7, budget=25, out='unused-run')
        row = one_run(config, 'null', 'toy.habit')
        require_portable(row)
        self.assertIn('error', row)
        text = record_row(row)
        self.assertIn('not committed', text)
        self.assertIn('no: ValueError:', text)
        self.assertIn('not measured', text)
