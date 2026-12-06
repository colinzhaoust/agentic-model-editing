"""Generated-only steering skips each batch prefill; next read backends/hf.py."""
import unittest
from tests.framework_support import ROOT
from tests.backends.test_framework_hf import AVAILABLE, tiny_subject
from agentic_model_editing.backends.fake import FakeSubject


class FakeScopeTests(unittest.TestCase):
    def test_one_token_backend_has_no_generated_residual_to_edit(self):
        subject=FakeSubject()
        before=subject.read_logits(['signal A strength 2 habit'],['A','B'])
        with subject.edited(subject.edit_residual(1,'add',[1.]*subject.d_model,1.,scope='generated')):
            self.assertEqual(subject.read_logits(['signal A strength 2 habit'],['A','B']),before)


@unittest.skipUnless(AVAILABLE,'torch/transformers/tokenizers not installed; no downloads allowed')
class HFScopeTests(unittest.TestCase):
    def test_hook_skips_prefill_for_each_batch_and_restores(self):
        import torch
        subject=tiny_subject()
        block=subject.layers[0]
        original=set(block._forward_hooks)
        edit=subject.edit_residual(0,'add',[1.]*subject.d_model,1.,scope='generated')
        x=torch.zeros(1,1,subject.d_model)
        with subject.edited(edit):
            hook=block._forward_hooks[next(iter(set(block._forward_hooks)-original))]
            for _ in range(2):
                subject._generation_batch=object()
                self.assertIs(hook(block,(),x),x)
                self.assertTrue(torch.equal(hook(block,(),x),torch.ones_like(x)))
            subject._generation_batch=None
            self.assertIs(hook(block,(),x),x)
        self.assertEqual(set(block._forward_hooks),original)
