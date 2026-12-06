"""Published benchmark records keep the table's fields and never carry fitted word lists (they can come from private data)."""
import json
import unittest

from agentic_model_editing.benchmark_records import record_row, summary_record


class SummaryRecord(unittest.TestCase):
    def record(self):
        arm = dict(ids=['a', 'b'], groups=['g', 'h'], cases=['C1', 'C2'], scores=[1.0, 0.0], mean=0.5, extra='x')
        policy = {'route': {'score': {'tool': 'text.bow_score', 'args': {'vocabulary': ['w%d' % i for i in range(20)],
                                                                         'weights': [0.1] * 20, 'bias': 0.0}},
                            'threshold': 0.5, 'comparator': 'ge', 'above': [], 'below': []}}
        verdict = dict(claim=False, claim_refused=['x'], comparisons={k: dict(difference=0.0, interval=[0.0, 0.0])
                                                                       for k in ('unedited', 'placebo', 'best_prompt')})
        return dict(model_name='m', benchmark=dict(problem='p', controller='c'), config=dict(seed=7, out='/tmp/x'),
                    policy=policy, edited=arm, controls=dict(unedited=arm, placebo=arm, best_prompt=arm),
                    verdict=verdict, passes=dict(controller=1, referee=2), candidate_table=[{'big': 1}])

    def test_drops_bulk_and_fingerprints_words(self):
        s = summary_record(self.record())
        self.assertNotIn('candidate_table', s)
        self.assertNotIn('out', s['config'])
        self.assertNotIn('extra', s['edited'])
        text = json.dumps(s)
        self.assertNotIn('"w3"', text)
        self.assertIn('words[20] sha256:', text)
        self.assertIn('words[20]', record_row(s))


class RowVersions(unittest.TestCase):
    """A row says which version of the controller produced it, so a record of an earlier version is not read as current."""
    def row(self, **extra):
        record = SummaryRecord().record()
        record['benchmark']['controller'] = 'grid.openings'
        record['config']['controller'] = {'name': 'grid.openings', 'args': {}}
        record.update(components_exercised=['grid.openings', 'text.fit_bow'], **extra)
        return record

    def components(self, version):
        tools = [dict(name='text.fit_bow', version='2-A', args={}), dict(name='head.scale', version='1-A', args={})]
        return dict(controller=dict(name='grid.openings', version=version, args={}), problem=dict(name='p', version='1-A', args={}),
                    referee=dict(name='paired.three_number', version='1-A', args={}), tools=tools)

    def test_published_records_are_labelled_with_the_version_that_made_them(self):
        from pathlib import Path
        from agentic_model_editing.benchmark_records import render
        from agentic_model_editing.registry import get
        root = Path(__file__).resolve().parents[2]
        current = get('grid.openings').version
        self.assertEqual(current, '2-A')
        # The two records written before versions were kept; later records carry component_versions.
        rows = [json.loads(path.read_text()) for path in sorted((root/'results/benchmarks').glob('grid.openings*.json'))]
        earlier = [row for row in rows if 'component_versions' not in row]
        self.assertEqual(len(earlier), 2)
        self.assertTrue(all(row['component_versions']['grid.openings'] == current for row in rows if row not in earlier))
        for row in earlier:
            self.assertIn('| grid.openings 1-A (an earlier version; the current one is 2-A) |', '| ' + record_row(row))
        table = render(root/'results/benchmarks')
        self.assertIn('controller and version', table)
        self.assertEqual(table.count('grid.openings 1-A (an earlier version; the current one is 2-A)'), 2)
        self.assertEqual(table, (root/'benchmarks/table.md').read_text().split('\n\n', 1)[1])

    def test_new_summaries_keep_versions_and_unknown_ones_say_so(self):
        from agentic_model_editing.registry import get
        current = get('grid.openings').version
        summary = summary_record(self.row(components=self.components(current)))
        self.assertEqual(summary['component_versions'], {'grid.openings': current, 'p': '1-A', 'paired.three_number': '1-A', 'text.fit_bow': '2-A'})
        self.assertIn('| grid.openings ' + current + ' | 7 |', record_row(summary))
        earlier = summary_record(self.row(components=self.components('1-A')))
        self.assertIn('grid.openings 1-A (an earlier version; the current one is ' + current + ')', record_row(earlier))
        self.assertIn('grid.openings (version not recorded)', record_row(summary_record(self.row())))
        self.assertIn('grid.openings (version not recorded)', record_row(summary_record(self.row(code_version='another-source'))))


if __name__ == '__main__':
    unittest.main()
