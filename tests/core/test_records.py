"""All writers must emit portable records; next read records.py and add_record.py."""
import copy
import json
import re
from pathlib import Path
import tempfile
import unittest
from agentic_model_editing import run
from agentic_model_editing.records import model_identity, private_path, require_portable, scrub
from agentic_model_editing.checkpoint import atomic_json
from agentic_model_editing.doctor import check_record
from tests.framework_support import ROOT, cli
from tests.examples import test_replay
from scripts.add_record import add_record, publishable


class RecordTests(unittest.TestCase):
    def test_identity_snapshot_explicit_and_local(self):
        with tempfile.TemporaryDirectory() as directory:
            snapshot=Path(directory)/'models--ORG--NAME'/'snapshots'/'abc123'
            identity=model_identity(snapshot)
            self.assertEqual(identity['model_name'],'ORG/NAME')
            self.assertEqual(identity['model_revision'],'abc123')
            self.assertEqual(model_identity(snapshot,'public/name')['model_name'],'public/name')
            self.assertEqual(model_identity(Path(directory)/'weights')['model_name'],'weights')
        self.assertEqual(model_identity('ORG/NAME')['model_name'],'ORG/NAME')
        with self.assertRaises(ValueError):
            model_identity('ORG/NAME','/private/model')

    def test_every_written_record_is_path_free(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            record=run(controller='null',out=str(root/'run'),limit=3)
            for field in ('model_name','model_revision','architecture','precision'):
                self.assertIn(field,record)
                self.assertIn(field,record['subject']['config'])
            result,parity=test_replay.ReplayTests().invoke(root/'replay')
            self.assertEqual(result.returncode,0,result.stderr)
            doctor=check_record(str(root/'models--ORG--NAME/snapshots/abc'), 'float32',
                [dict(name='load',status='FAIL',value='cannot load '+str(root/'weights'))], 'test')
            atomic_json(root/'doctor.json',doctor)
            self.assertEqual(doctor['model_name'],'ORG/NAME')
            self.assertEqual(doctor['model_revision'],'abc')
            kinds=set()
            for path in root.rglob('*'):
                if path.suffix in ('.json','.jsonl'):
                    rows=[json.loads(line) for line in path.read_text().splitlines()] if path.suffix=='.jsonl' else [json.loads(path.read_text())]
                    for row in rows:
                        require_portable(row)
                        def check_values(value):
                            if isinstance(value, dict):
                                for key, child in value.items():
                                    check_values(key); check_values(child)
                            elif isinstance(value, list):
                                for child in value:
                                    check_values(child)
                            elif isinstance(value, str):
                                self.assertFalse(value.startswith('/'), path.name)
                                self.assertIsNone(re.search(r'/(?:Users|home)/|~/', value), path.name)
                        check_values(row)
                    kinds.add(path.name)
            self.assertTrue({'result.json','trajectory.jsonl','resume.json','doctor.json','parity.json'} <= kinds)
            self.assertTrue(any(name.startswith('arm-') for name in kinds))
            self.assertEqual(record,run(controller='null',out=str(root/'run'),limit=3))

    def test_scrub_keys_errors_nested_home_patterns_and_idempotence(self):
        with tempfile.TemporaryDirectory() as directory:
            path=str(Path(directory)/'secret-model')
            data={path:[path,{'error':'cannot load '+path,'url':'https://example.org/a'}]}
            clean=scrub(data)
            require_portable(clean)
            self.assertEqual(scrub(clean),clean)
            self.assertNotIn('secret-model',json.dumps(clean))
        for text in ['~'+'/models', 'C:'+'\\Users\\account\\model', 'error:'+'/'+'home'+'/account/model', '/']:
            with self.assertRaises(ValueError):
                require_portable({'value':text})
            require_portable(scrub(text))

    def test_a_closing_markup_tag_in_a_reply_is_not_a_path(self):
        # A thinking model ends its reasoning with </think>; scrubbing it would change the stored reply and its grade.
        reply='Okay, done.\n</think>\n\nThe answer is \\boxed{12}. Speed is 3 km/h.'
        self.assertEqual(scrub(reply),reply)
        self.assertFalse(private_path(reply))
        text='see </think> and '+'/'+'home'+'/someone/file.txt'      # built in pieces: no literal home path in the repository
        self.assertNotEqual(scrub(text),text)
        self.assertIn('</think>',scrub(text))

    def test_publication_scrubs_replies_routes_and_rejects_paths(self):
        sample=json.loads((ROOT/'results/replays/llama-3.2-3b-pushback-grid-seed7.json').read_text())
        sample['rendered_first_prompt']='PRIVATE PROMPT'
        sample['arms']['frozen']['differences']=[dict(id='id',stored_text='PRIVATE REPLY')]
        sample['routes']['rows']=[dict(id='id',actual='PRIVATE ROUTE')]
        sample['unknown']={'reply':'PRIVATE EXTRA'}
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'replay.json';path.write_text(json.dumps(sample))
            dest=add_record(path,Path(directory)/'results')
            self.assertNotIn('PRIVATE',dest.read_text())
            self.assertEqual(add_record(path,Path(directory)/'results'),dest)
            sample['model_revision']='changed';path.write_text(json.dumps(sample))
            with self.assertRaisesRegex(ValueError,'different record'):
                add_record(path,Path(directory)/'results')
            sample['unknown']={'path':str(path)}
            with self.assertRaisesRegex(ValueError,'absolute'):
                publishable(sample)

    def test_publication_validation_and_doctor_destination(self):
        sample=json.loads((ROOT/'results/replays/llama-3.2-3b-pushback-grid-seed7.json').read_text())
        for key,value in [('n',0),('identical_credit',999),('agreement',.1),('framework_score',float('nan'))]:
            invalid=copy.deepcopy(sample);invalid['arms']['frozen'][key]=value
            with self.assertRaises(ValueError):
                publishable(invalid)
        invalid=copy.deepcopy(sample);invalid['passed']=False
        with self.assertRaises(ValueError):
            publishable(invalid)
        for interval in ([.5,-.5],[float('nan'),1.],[0.],None):
            invalid=copy.deepcopy(sample);invalid['paired_difference']['interval']=interval
            with self.assertRaises(ValueError):
                publishable(invalid)
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            row=check_record('ORG/NAME','bfloat16',[dict(name='load',status='PASS',value=True)],'test')
            atomic_json(root/'doctor.json',row)
            destination=add_record(root/'doctor.json',root/'results')
            self.assertEqual(destination.relative_to(root/'results').as_posix(),'model_checks/ORG/NAME.json')

    def test_model_name_cli_flags(self):
        from agentic_model_editing.cli import parser,command_config
        args=parser().parse_args(['run','--model','/private/model','--model-name','ORG/NAME'])
        self.assertEqual(command_config(args)['subject']['model_name'],'ORG/NAME')
        args=parser().parse_args(['doctor','--model-name','ORG/NAME'])
        self.assertEqual(args.model_name,'ORG/NAME')
        with tempfile.TemporaryDirectory() as directory:
            result=cli('run','--controller','null','--model','fake','--model-name','public/fake','--limit','1','--out',directory)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads((Path(directory)/'result.json').read_text())['model_name'],'public/fake')

    def test_library_flag_is_never_requested_by_the_read_path(self):
        for path in (ROOT/'src').rglob('*.py'):
            self.assertNotIn('output_hidden_states=True',path.read_text(),path.name)
        source=(ROOT/'src/agentic_model_editing/backends/hf.py').read_text()
        self.assertNotIn("'output_hidden_states'",source)

    def test_trajectory_payload_paths_are_scrubbed(self):
        from agentic_model_editing import Session
        from agentic_model_editing.backends.fake import FakeSubject
        from agentic_model_editing.registry import get
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'trajectory.jsonl'
            session=Session(FakeSubject(),get('toy.habit').call(),trajectory=path)
            session.tools('read.logits',prompts=[str(Path(directory)/'private')],tokens=['A','B'])
            for line in path.read_text().splitlines():
                require_portable(json.loads(line))
            self.assertNotIn(str(directory),path.read_text())

    def test_import_receipt_metadata_does_not_leak_paths(self):
        from tests.examples.stored_fixture import stored_run
        from agentic_model_editing.importers.gated_policy_v1 import load
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);stored_run(root)
            source=root/'policy.json';bundle=json.loads(source.read_text())
            bundle['provenance']={'source':str(root/'private')}
            source.write_text(json.dumps(bundle))
            load(source,root/'imported')
            require_portable(json.loads((root/'imported/import.json').read_text()))
