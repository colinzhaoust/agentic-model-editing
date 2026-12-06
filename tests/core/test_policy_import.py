"""Nested policy validation, strict importing and relative parameter files."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from tests.framework_support import ROOT
from tests.examples.stored_fixture import stored_run
from agentic_model_editing.policy import load_policy, validate_policy
from agentic_model_editing.importers.gated_policy_v1 import load, convert


class ImportTests(unittest.TestCase):
    def test_side_files_and_nested_policy(self):
        with tempfile.TemporaryDirectory() as directory:
            _,_,bundle=stored_run(directory)
            policy=load(Path(directory)/'policy.json')
            self.assertEqual(policy,load_policy(Path(directory)/'policy_imported/policy.json'))
            files=list((Path(directory)/'policy_imported').glob('readout_*.json'))
            self.assertEqual(len(files),2)
            self.assertIn('$file',(Path(directory)/'policy_imported/policy.json').read_text())
            for field in ('mystery',):
                bad=copy.deepcopy(bundle);bad['readouts']['passage'][field]=True
                with self.assertRaisesRegex(ValueError,field):convert(bad)
            bad=copy.deepcopy(bundle);bad['writes']['keep'][0]['kind']='unrecognized'
            with self.assertRaisesRegex(ValueError,'writes.keep.kind'):convert(bad)

    def test_file_cycle_and_unknown_comparator(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'cycle.json';path.write_text('{"$file":"cycle.json"}')
            with self.assertRaisesRegex(ValueError,'cyclic'):load_policy(path)
            _,_,bundle=stored_run(Path(directory)/'sample')
            policy=convert(bundle);policy['route']['comparator']='maybe'
            with self.assertRaisesRegex(ValueError,'comparator'):validate_policy(policy)

    def test_arbitrary_depth(self):
        policy=[]
        for _ in range(12):
            policy={'route':dict(score={'tool':'text.bow_score','args':dict(vocabulary=['x'],weights=[1.])},
                                 threshold=.5,comparator='ge',above=policy,below=[],missing='below')}
        self.assertEqual(validate_policy(policy),policy)

    def test_session_resolves_file_relative_to_policy(self):
        from agentic_model_editing import Session
        from agentic_model_editing.backends.fake import FakeSubject
        from agentic_model_editing.registry import get
        with tempfile.TemporaryDirectory() as directory:
            directory=Path(directory)
            (directory/'args.json').write_text('{"text":"Answer:"}')
            (directory/'policy.json').write_text('[{"tool":"reply.prefix","args":{"$file":"args.json"}}]')
            session=Session(FakeSubject(),get('toy.habit').call())
            session.commit(directory/'policy.json')
            self.assertEqual(session.committed,[{'tool':'reply.prefix','args':{'text':'Answer:'}}])
