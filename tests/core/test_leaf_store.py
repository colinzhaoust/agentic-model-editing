"""Run files keep each distinct policy leaf once, and every reader gives back the per-item view; next read leaf_store.py."""
import json
import tempfile
import unittest
from pathlib import Path
from tests.framework_support import ROOT, cli

LEAF = [{'tool': 'steer.add_direction', 'args': {'layer': 1, 'dose': 4.0, 'vector': [0.5, -0.5]}}]


def arm(leaves):
    return {'scores': [1.0] * len(leaves), 'ids': [str(i) for i in range(len(leaves))], 'leaves': leaves}


class PackTests(unittest.TestCase):
    def test_round_trip_keeps_order_abstentions_and_everything_else(self):
        from agentic_model_editing.leaf_store import pack_leaves, unpack_leaves
        value = {'edited': arm([LEAF, [], None, LEAF, []]), 'policy': {'leaves': 'not an evaluation'}, 'n': 3}
        packed = pack_leaves(value)
        self.assertEqual(packed['edited']['leaf_table'], [LEAF, [], None])
        self.assertEqual(packed['edited']['leaf_index'], [0, 1, 2, 0, 1])
        self.assertNotIn('leaves', packed['edited'])
        self.assertEqual(packed['policy'], {'leaves': 'not an evaluation'})     # only evaluations are packed
        self.assertEqual(unpack_leaves(packed), value)
        self.assertEqual(pack_leaves(packed), packed)                            # packing twice changes nothing

    def test_the_per_item_view_is_a_copy_for_each_item(self):
        from agentic_model_editing.leaf_store import pack_leaves, unpack_leaves
        leaves = unpack_leaves(pack_leaves(arm([LEAF, LEAF])))['leaves']
        leaves[0][0]['args']['dose'] = -1.0
        self.assertEqual(leaves[1][0]['args']['dose'], 4.0)

    def test_an_old_record_reads_as_it_is_and_a_damaged_index_is_refused(self):
        from agentic_model_editing.leaf_store import unpack_leaves
        old = {'schema_version': 1, 'edited': arm([LEAF, None])}
        self.assertEqual(unpack_leaves(old), old)
        with self.assertRaisesRegex(ValueError, 'leaf_index points outside leaf_table'):
            unpack_leaves({'scores': [1.0], 'leaf_table': [LEAF], 'leaf_index': [1]})


class RunFileTests(unittest.TestCase):
    """A routed toy run: the files hold the packed form, run(), ame report and the readers the per-item one."""
    @classmethod
    def setUpClass(cls):
        import agentic_model_editing as ame
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name)/'route'
        cls.record = ame.run(problem='toy.habit', controller='grid.route', out=str(cls.out))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def arms(self, record):
        return [record['edited'], record['controls']['unedited'], record['controls']['placebo'], record['controls']['best_prompt']]

    def test_result_file_is_schema_2_with_a_leaf_table_per_arm(self):
        stored = json.loads((self.out/'result.json').read_text())
        self.assertEqual(stored['schema_version'], 2)
        for value in self.arms(stored):
            self.assertNotIn('leaves', value)
            self.assertEqual(len(value['leaf_index']), len(value['scores']))
        self.assertEqual(len(stored['edited']['leaf_table']), 2)                # the route's two leaves, once each
        self.assertNotIn('"leaves"', (self.out/'result.json').read_text())

    def test_run_and_the_readers_give_the_per_item_leaves(self):
        from agentic_model_editing.cli import load_record
        from agentic_model_editing.leaf_store import read_record
        self.assertEqual(len(self.record['edited']['leaves']), 200)
        for read in (read_record(self.out), read_record(self.out/'result.json'), load_record(self.out)):
            self.assertEqual(read['edited']['leaves'], self.record['edited']['leaves'])
            self.assertEqual(read['controls'], self.record['controls'])

    def test_trajectory_and_arm_files_are_packed_and_read_back_whole(self):
        from agentic_model_editing.leaf_store import read_events
        text = (self.out/'trajectory.jsonl').read_text()
        self.assertNotIn('"leaves"', text)
        evaluations = [e for e in read_events(self.out/'trajectory.jsonl') if e['action'] == 'evaluate']
        self.assertTrue(evaluations)
        for event in evaluations:
            self.assertEqual(len(event['result']['leaves']), len(event['result']['scores']))
        for path in self.out.glob('arm-*.json'):
            self.assertNotIn('"leaves"', path.read_text())
            self.assertIn('leaf_index', json.loads(path.read_text())['result'])

    def test_a_rerun_reuses_the_stored_arms_and_result_unchanged(self):
        import agentic_model_editing as ame
        again = ame.run(problem='toy.habit', controller='grid.route', out=str(self.out))
        self.assertEqual(again['edited'], self.record['edited'])
        self.assertEqual(again['controls'], self.record['controls'])

    def test_a_record_of_schema_1_still_reports(self):
        from agentic_model_editing.leaf_store import read_record
        old = dict(read_record(self.out), schema_version=1)                     # the 0.8.0 shape: leaves per item
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp)/'result.json').write_text(json.dumps(old))
            new, before = cli('report', self.out), cli('report', tmp)
        self.assertEqual(before.returncode, 0, before.stderr)
        self.assertEqual(before.stdout.splitlines()[:-1], new.stdout.splitlines()[:-1])    # last line names the folder

    def test_replay_reads_a_trajectory_written_with_leaves_per_item(self):
        from agentic_model_editing import PassMeter, Session
        from agentic_model_editing.backends.fake import FakeSubject
        from agentic_model_editing.leaf_store import read_events
        from agentic_model_editing.registry import get
        with tempfile.TemporaryDirectory() as tmp:
            first = Session(FakeSubject(meter=PassMeter(25)), get('toy.habit').call(), trajectory=Path(tmp)/'new.jsonl')
            get('grid.route').call(first)
            old = Path(tmp)/'old.jsonl'       # the same events as 0.8.0 wrote them, a leaf per item
            old.write_text(''.join(json.dumps(e, sort_keys=True) + '\n' for e in read_events(Path(tmp)/'new.jsonl')))
            self.assertIn('"leaves"', old.read_text())
            self.assertNotIn('"leaves"', (Path(tmp)/'new.jsonl').read_text())
            for path in (old, Path(tmp)/'new.jsonl'):
                session = Session(FakeSubject(meter=PassMeter(25)), get('toy.habit').call())
                get('replay').call(session, path=str(path))
                self.assertEqual(session.result, first.result)

    def test_validation_accepts_schemas_1_and_2_and_checks_the_index_length(self):
        from agentic_model_editing.stats import validate_result
        stored = json.loads((self.out/'result.json').read_text())
        self.assertEqual(validate_result(stored), [])
        self.assertEqual(validate_result(dict(self.record, schema_version=1)), [])
        self.assertIn('unsupported schema_version; expected 1 or 2', validate_result(dict(stored, schema_version=3)))
        stored['edited']['leaf_index'] = stored['edited']['leaf_index'][1:]
        self.assertIn('edited.leaf_index must match scores length', validate_result(stored))

    def test_session_trajectory_property_gives_per_item_leaves(self):
        from agentic_model_editing import PassMeter, Session
        from agentic_model_editing.backends.fake import FakeSubject
        from agentic_model_editing.registry import get
        session = Session(FakeSubject(meter=PassMeter(25)), get('toy.habit').call())
        get('grid.route').call(session)
        evaluations = [e for e in session.trajectory if e['action'] == 'evaluate']
        self.assertTrue(evaluations and all('leaves' in e['result'] for e in evaluations))
        self.assertTrue(all('leaf_table' in e['result'] for e in session._trajectory if e['action'] == 'evaluate'))


class HarnessTrajectoryTests(unittest.TestCase):
    def test_tool_lines_are_packed_and_hashed_as_the_per_item_result(self):
        from types import SimpleNamespace
        from agentic_model_editing.harness.trajectory import Trajectory, digest, events
        result = arm([LEAF, LEAF, None])
        with tempfile.TemporaryDirectory() as tmp:
            log = Trajectory(Path(tmp)/'traj.jsonl')
            log.tool(SimpleNamespace(passes_used=1), {'name': 'evaluate'}, result)
            line = json.loads((Path(tmp)/'traj.jsonl').read_text())
            self.assertEqual(line['result']['leaf_index'], [0, 0, 1])
            self.assertEqual(line['result_sha256'], digest(result))
            self.assertEqual(events(Path(tmp)/'traj.jsonl')[0]['result'], result)


if __name__ == '__main__':
    unittest.main()
