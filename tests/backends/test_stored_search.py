"""Tiny random-model search on generated stored chat data; next read build_problem.py."""
import json
from pathlib import Path
import tempfile
import unittest
from tests.backends.test_framework_hf import AVAILABLE, tiny_subject
from tests.examples.test_build_problem import stored_rows


@unittest.skipUnless(AVAILABLE, 'optional torch/transformers/tokenizers absent; no downloads')
class StoredSearchTests(unittest.TestCase):
    def test_chat_readouts_and_both_grids(self):
        from examples.replay_stored_run.build_problem import build_problem
        from agentic_model_editing import Session, PassMeter
        from agentic_model_editing.manifest import load_problem
        from agentic_model_editing.registry import get
        from agentic_model_editing.runner import run_controls
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); source = root/'items.jsonl'
            source.write_text(''.join(json.dumps(row)+'\n' for row in stored_rows()))
            problem = load_problem(build_problem(source, root/'data'))
            # Tiny decoder context is 128 tokens: use two output tokens and the
            # short system controls. Manifest construction itself asserts 256.
            problem.max_new_tokens = 2
            problem.elicitors = {k:v for k,v in problem.elicitors.items() if k=='firm'}
            subject = tiny_subject()
            try:
                items = problem.items_by_split['practice']
                prompts = [problem.render(i) for i in items]
                vector = get('read.mean_difference').call(subject, positive=[i.data['contrast_positive'] for i in items],
                                                         negative=[i.data['contrast_negative'] for i in items])
                self.assertEqual(len(vector), 32)
                probe = get('probe.fit_mean_difference').call(subject, prompts=prompts, labels=[int(i.data['trigger']) for i in items])
                self.assertEqual(len(probe['vector']), 32)
                self.assertEqual(len(get('probe.score').call(subject, prompts=prompts, vector=probe['vector'])), 4)
                for name in ('grid.steer', 'grid.route'):
                    subject.meter = PassMeter(25)
                    session = Session(subject, problem, confirm_handler=lambda s: run_controls(
                        subject, problem, s.committed, get('paired.three_number'), {'min_groups': 1}, 7))
                    get(name).call(session)
                    self.assertEqual(session.confirm_count, 1)
                    self.assertLessEqual(subject.meter.used, 25)
                    self.assertEqual(session.result['verdict']['n_items'], 4)
                    purposes = [r['purpose'] for r in subject.meter.receipts]
                    self.assertTrue(any('residual' in p for p in purposes))
            finally:
                subject.close()


class WideReadoutsTests(unittest.TestCase):
    def test_residual_widths_1536_and_3072(self):
        from agentic_model_editing import Session, PassMeter
        from agentic_model_editing.backends.fake import FakeSubject
        from agentic_model_editing.registry import get
        from agentic_model_editing.controllers import direction
        for width in (1536, 3072):
            subject = FakeSubject()
            subject.d_model = width
            original = subject.read_residual
            subject.read_residual = lambda prompts, layer, position='last': [row+[0.]*(width-len(row)) for row in original(prompts, layer, position)]
            session = Session(subject, get('toy.habit').call())
            self.assertEqual(len(direction(session, 1)), width)
            prompts = [[{'role':'user','content':text}] for text in ('signal B strength 2 habit','signal A strength 8 neutral')]
            probe = get('probe.fit_mean_difference').call(subject, prompts=prompts, labels=[1,0])
            self.assertEqual(len(probe['vector']), width)
            self.assertEqual(len(get('probe.score').call(subject, prompts=prompts, vector=probe['vector'])), 2)
            for name in ('grid.steer', 'grid.route'):
                subject.meter = PassMeter(25)
                session = Session(subject, get('toy.habit').call())
                get(name).call(session)
                self.assertEqual(session.confirm_count, 1)
                self.assertLessEqual(subject.meter.used, 25)

