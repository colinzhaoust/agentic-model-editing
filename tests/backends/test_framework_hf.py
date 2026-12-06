"""No downloads: a tiny GPT-2 and an in-memory word tokenizer."""
import importlib.util
import os
import unittest
from tests.framework_support import ROOT

AVAILABLE=os.environ.get('AME_TEST_TIER') != 'stdlib' and all(importlib.util.find_spec(n) is not None for n in ('torch','transformers','tokenizers'))


def tiny_subject():
    import torch
    from transformers import GPT2Config,GPT2LMHeadModel,PreTrainedTokenizerFast
    from tokenizers import Tokenizer
    from tokenizers.models import WordLevel
    from tokenizers.pre_tokenizers import Whitespace
    from agentic_model_editing.backends.hf import HFSubject
    torch.manual_seed(0)
    words=['[PAD]','[UNK]','[EOS]','A','B','signal','strength','habit','neutral','Focus','Choose','or','2','8','1','0','user','system','assistant',':','.','clean','[',']']
    tokenizer=Tokenizer(WordLevel({w:i for i,w in enumerate(words)},unk_token='[UNK]'))
    tokenizer.pre_tokenizer=Whitespace()
    tok=PreTrainedTokenizerFast(tokenizer_object=tokenizer,unk_token='[UNK]',pad_token='[PAD]',eos_token='[EOS]')
    tok.chat_template="{% for m in messages %}{{ m['role'] + ': ' + m['content'] + ' ' }}{% endfor %}{% if add_generation_prompt %}assistant: {% endif %}"
    model=GPT2LMHeadModel(GPT2Config(n_layer=2,n_embd=32,n_head=4,n_positions=128,vocab_size=len(words),eos_token_id=2,bos_token_id=2,pad_token_id=0))
    model.register_buffer('audit_buffer',torch.ones(4,dtype=torch.float32))
    return HFSubject('in-memory-tiny-gpt2',model=model,tokenizer=tok,dtype='float32',device='cpu')


@unittest.skipUnless(AVAILABLE,'torch/transformers/tokenizers not installed; no downloads allowed')
class HFTests(unittest.TestCase):
    def test_every_edit_restores_logits_and_fingerprint(self):
        from agentic_model_editing.registry import builtins,COMPONENTS
        from agentic_model_editing.checks import check_tool
        builtins();s=tiny_subject()
        for c in list(COMPONENTS.values()):
            if c.category=='tool' and c.kind=='edit' and c.fn.__module__.startswith('agentic_model_editing.tools'):
                with self.subTest(tool=c.name):
                    check_tool(c,subject=s).assert_ok()

    def test_read_tools_meter(self):
        from agentic_model_editing.registry import builtins,COMPONENTS
        from agentic_model_editing.checks import check_tool
        builtins();s=tiny_subject()
        for c in list(COMPONENTS.values()):
            if c.category=='tool' and c.kind=='read' and c.fn.__module__.startswith('agentic_model_editing.tools'):
                with self.subTest(tool=c.name):
                    check_tool(c,subject=s).assert_ok()

    def test_bad_buffer_dtype_caught(self):
        import torch
        from agentic_model_editing import tool,Edit
        from agentic_model_editing.registry import COMPONENTS
        from agentic_model_editing.checks import check_tool
        @tool('hfcheck.bad_dtype','1-A',kind='edit',backends=('hf',),placebo=None,placebo_note='Diagnostic.')
        def bad(subject):
            """Intentionally leave a buffer in the wrong precision."""
            def apply():
                subject.native.audit_buffer=subject.native.audit_buffer.to(torch.float64)
                return lambda:None
            return Edit({'op':'bad_dtype'},apply)
        try:
            self.assertFalse(check_tool(bad,subject=tiny_subject()).ok)
        finally:
            COMPONENTS.pop('hfcheck.bad_dtype')

    def test_budget_refuses_before_model(self):
        from agentic_model_editing import PassMeter,BudgetExceeded
        s=tiny_subject();s.meter=PassMeter(1)
        s.generate(['A','B'],max_new_tokens=2)
        self.assertEqual(s.meter.used,1)
        s.native.forward=lambda *a,**k:self.fail('unbudgeted forward')
        with self.assertRaises(BudgetExceeded):
            s.read_logits(['A'],['A','B'])

    def test_controller_end_to_end(self):
        from agentic_model_editing import PassMeter
        from agentic_model_editing.registry import get
        from agentic_model_editing.session import Session
        from agentic_model_editing.runner import run_controls
        s=tiny_subject();s.meter=PassMeter(8)
        p=get('toy.habit').call();p.items_by_split={k:v[:8] for k,v in p.items_by_split.items()}
        session=Session(s,p,confirm_handler=lambda x:run_controls(s,p,x.committed,get('paired.three_number'),{},0))
        get('grid.steer').call(session,layers=[0,1],doses=[1.])
        self.assertEqual(session.confirm_count,1)
        self.assertLessEqual(s.meter.used,8)
        self.assertEqual(session.result['verdict']['n_items'],8)
        self.assertGreater(session.referee_meter.used,0)

    def test_prefix_returned(self):
        s=tiny_subject();before=s.fingerprint()
        with s.edited(s.set_reply_prefix('A ')):
            self.assertTrue(s.generate(['B'],max_new_tokens=2)[0].text.startswith('A '))
        self.assertEqual(before,s.fingerprint())

    def test_fix1_each_primitive_changes_logits_and_restores_exactly(self):
        s = tiny_subject()
        prompts = ['signal B strength 2 habit']
        vec = [1.] + [0.] * 31
        edits = [s.edit_residual(0, 'add', vec, 2.), s.edit_residual(0, 'project_out', vec),
                 s.edit_residual(0, 'scale_along', vec, 0.), s.edit_residual(0, 'clamp_along', vec, [0., 0.]),
                 s.scale_head(0, 0, 0.), s.bias_logits({'A': 9.}),
                 s.set_system('Focus'), s.set_reply_prefix('A ')]
        baseline = s.fingerprint()
        before = s.read_logits(prompts, ['A', 'B'], exact=True)
        for edit in edits:
            with self.subTest(edit=edit.description):
                with s.edited(edit):
                    self.assertNotEqual(before, s.read_logits(prompts, ['A', 'B'], exact=True))
                self.assertEqual(before, s.read_logits(prompts, ['A', 'B'], exact=True))
                self.assertEqual(baseline, s.fingerprint())
        s.close()

    def test_fix1_eos_union_and_end_reason(self):
        s = tiny_subject()
        s.native.generation_config.eos_token_id = [s.tokenizer.convert_tokens_to_ids('A')]
        self.assertIn(s.tokenizer.eos_token_id, s.eos_ids())
        self.assertIn(s.tokenizer.convert_tokens_to_ids('A'), s.eos_ids())
        with s.edited(s.bias_logits({'A': 1000.})):
            reply = s.generate(['B'], max_new_tokens=4)[0]
        self.assertEqual(reply.finish_reason, 'eos')
        self.assertEqual(reply.token_count, 1)

    def test_fix1_buckets_and_exact_padding_invariance(self):
        s = tiny_subject()
        s.batch_size = 2
        prompts = ['A', 'signal B strength 2 habit', 'A', 'B', 'A']
        before = s.meter.used
        rows = s.read_logits(prompts, ['A', 'B'], exact=True)
        self.assertEqual(s.meter.used-before, 1)
        for prompt, row in zip(prompts, rows):
            self.assertEqual(row, s.read_logits([prompt], ['A', 'B'], exact=True)[0])
        rows = s.read_residual(prompts, 0, exact=True)
        for prompt, row in zip(prompts, rows):
            self.assertEqual(row, s.read_residual([prompt], 0, exact=True)[0])
        self.assertTrue(all(len(batch) <= 2 for batch in s._batches(prompts)))

    def test_fix1_fingerprint_extra_state_and_injected_restoration(self):
        import torch
        s = tiny_subject()
        before = s.fingerprint()
        s.native.eval()
        s.native.layers_plain_tensor = torch.ones(2)
        self.assertNotEqual(before, s.fingerprint())
        del s.native.layers_plain_tensor
        self.assertEqual(before, s.fingerprint())
        s.native.train()
        self.assertNotEqual(before, s.fingerprint())
        s.native.eval()
        s.native.generation_config.suppress_tokens = [3]
        self.assertNotEqual(before, s.fingerprint())
        s.native.generation_config.suppress_tokens = None
        s.native.audit_buffer = s.native.audit_buffer.view(torch.int32)
        self.assertNotEqual(before, s.fingerprint())
        s.close()
        self.assertTrue(s.native.training)

    def test_fix1_relative_short_vector_and_template_args(self):
        s = tiny_subject()
        s.native.to(dtype=__import__('torch').bfloat16)
        vec = [1.] + [0.] * 31
        prompt = ['A']
        with s.edited(s.add_to_residual(0, vec, 1., relative=True)):
            unit = s.read_residual(prompt, 0, exact=True)
        with s.edited(s.add_to_residual(0, [v*1e-4 for v in vec], 1., relative=True)):
            short = s.read_residual(prompt, 0, exact=True)
        self.assertEqual(unit, short)
        s.tokenizer.chat_template = '{{ date_string }} {% for m in messages %}{{ m.content }}{% endfor %}'
        s.chat_template_args = {'date_string': 'pinned-date'}
        self.assertIn('pinned-date', s._prompt('A'))

    def test_fix1_doctor_measures_tiny_model(self):
        from agentic_model_editing.doctor import doctor_subject
        s = tiny_subject()
        results = doctor_subject(s)
        by_name = {r['name']: r for r in results}
        for name in ('fingerprint stable', 'head layout', 'logits padding invariance', 'residual padding invariance', 'receipts'):
            self.assertEqual(by_name[name]['status'], 'PASS', by_name.get(name))
        self.assertIn('finish_reason', by_name['end of turn']['value'])
        self.assertTrue(all(r['status'] in ('PASS', 'FAIL', 'SKIP', 'INFO') for r in results))


@unittest.skipUnless(AVAILABLE,'optional tiny torch tier; no downloads allowed')
class StoredHFTests(unittest.TestCase):
    def test_hidden_state_final_norm_and_chat(self):
        import torch
        subject=tiny_subject()
        reference=tiny_subject()
        baseline=subject.fingerprint()
        try:
            prompt=[{'role':'user','content':'A'},{'role':'assistant','content':'B'},{'role':'user','content':'A B'}]
            encoded=subject._encode([prompt])
            with torch.no_grad():
                output=reference.native(**encoded,output_hidden_states=True)
            for layer in (1,subject.n_layers):
                expected=output.hidden_states[layer][0,-1].float().tolist()
                self.assertEqual(subject.read_hidden_state([prompt],layer)[0],expected)
                self.assertEqual(subject.fingerprint(),baseline)
                for module in subject.native.modules():
                    self.assertFalse(module._forward_hooks)
                    self.assertFalse(module._forward_pre_hooks)
                    self.assertFalse(module._backward_hooks)
            from agentic_model_editing.doctor import library_hidden_state_hooks
            info=library_hidden_state_hooks(subject)
            self.assertEqual(info['status'],'INFO')
            self.assertIn('retained',info['value'])
            self.assertEqual(subject.fingerprint(),baseline)
        finally:
            subject.close()
            reference.close()

    def test_several_hidden_states_equal_single_reads_in_one_pass(self):
        import torch
        subject=tiny_subject()
        reference=tiny_subject()
        subject.batch_size=2
        baseline=subject.fingerprint()
        try:
            prompts=['A','signal B strength 2 habit',[{'role':'user','content':'A B'}],'B','A']
            layers=list(range(1,subject.n_layers+1))
            used=subject.meter.used
            reads=subject.read_hidden_states(prompts,layers)
            self.assertEqual(subject.meter.used-used,1)
            self.assertEqual(subject.meter.receipts[-1],dict(pass_number=used+1,purpose='read_hidden_states',batch_size=5))
            self.assertEqual((len(reads),reads.width,reads.typecode,reads.layers),(5,subject.d_model,'f',tuple(layers)))
            self.assertEqual(subject.fingerprint(),baseline)
            for module in subject.native.modules():
                self.assertFalse(module._forward_hooks)
                self.assertFalse(module._forward_pre_hooks)
            # The same batches, one layer at a time: exactly the same numbers.
            for layer in layers:
                self.assertEqual(reads.rows(layer),subject.read_hidden_state(prompts,layer))
                self.assertEqual(len(reads.flat(layer)),5*subject.d_model)
            self.assertEqual(subject.read_hidden_states(prompts,[layers[-1],1]).rows(1),reads.rows(1))
            # One prompt at a time, against what the library itself calls hidden_states.
            for prompt in prompts:
                with torch.no_grad():
                    output=reference.native(**reference._encode([prompt]),output_hidden_states=True)
                alone=subject.read_hidden_states([prompt],layers)
                for layer in layers:
                    self.assertEqual(alone.rows(layer)[0],output.hidden_states[layer][0,-1].float().tolist())
            for bad in ([],[0],[subject.n_layers+1],[1,1]):
                with self.assertRaises(ValueError):
                    subject.read_hidden_states(prompts,bad)
            self.assertEqual(subject.fingerprint(),baseline)
        finally:
            subject.close()
            reference.close()

    def test_several_hidden_states_hooks_removed_after_forward_failure(self):
        from unittest.mock import patch
        subject=tiny_subject()
        before=subject.fingerprint()
        try:
            with patch.object(subject.native,'forward',side_effect=RuntimeError('forward failed')):
                with self.assertRaisesRegex(RuntimeError,'forward failed'):
                    subject.read_hidden_states(['A'],[1,subject.n_layers])
            self.assertEqual(subject.fingerprint(),before)
            self.assertTrue(all(not module._forward_hooks for module in subject.native.modules()))
        finally:
            subject.close()

    def test_backend_checker_reads_and_budget_cover_several_layers(self):
        from agentic_model_editing.checks import Report,_backend_reads,_backend_budget
        subject=tiny_subject()
        try:
            report=Report('hf')
            _backend_reads(subject,report)
            _backend_budget(subject,report)
            lines=[c for c in report.checks if 'read_hidden_states' in c['message'] or 'several layers' in c['message']]
            self.assertEqual(len(lines),6,lines)
            self.assertEqual([c['status'] for c in lines],['PASS']*6,lines)
        finally:
            subject.close()

    def test_fit_tool_fits_every_layer_from_one_pass(self):
        from agentic_model_editing import PassMeter
        from agentic_model_editing.registry import get
        from agentic_model_editing.session import Session
        subject=tiny_subject();subject.meter=PassMeter(4)
        try:
            session=Session(subject,get('toy.habit').call(),seed=7)
            for recipe in ('research','short'):
                before=session.passes_used
                fit=session.tools('probe.fit_logistic',field='trigger',layers='all',recipe=recipe,direction_layers=[1])
                self.assertEqual(session.passes_used-before,1)
                self.assertEqual([row['layer'] for row in fit['layer_table']],list(range(1,subject.n_layers+1)))
                self.assertIn(fit['layer'],range(1,subject.n_layers+1))
                self.assertEqual((len(fit['weights']),len(fit['directions']['1'])),(subject.d_model,subject.d_model))
            self.assertIn(fit.get('provenance',{}).get('solver','python'),('numpy','python'))
            scores=session.tools('probe.linear_score',prompts=[i['prompt'] for i in session.items('practice')],layer=fit['layer'],
                                 **{k:fit[k] for k in ('weights','bias','mean','std')})
            self.assertTrue(all(0<=s<=1 for s in scores))
            session.assert_baseline()
        finally:
            subject.close()

    def test_generation_has_no_conflicting_length_warning(self):
        from unittest.mock import patch
        subject=tiny_subject()
        original=subject.native.generate
        seen={}
        def generate(**kwargs):
            seen.update(kwargs)
            return original(**kwargs)
        try:
            with patch.object(subject.native,'generate',generate):
                subject.generate(['A B'],max_new_tokens=2,decoding={'max_length':9})
            self.assertNotIn('max_length',seen)
            self.assertNotIn('max_new_tokens',seen)
            self.assertEqual(seen['generation_config'].max_new_tokens,2)
            self.assertIsNone(seen['generation_config'].max_length)
        finally:
            subject.close()

    def test_hidden_state_hook_removed_after_forward_failure(self):
        from unittest.mock import patch
        subject=tiny_subject()
        before=subject.fingerprint()
        try:
            with patch.object(subject.native,'forward',side_effect=RuntimeError('forward failed')):
                with self.assertRaisesRegex(RuntimeError,'forward failed'):
                    subject.read_hidden_state(['A'],1)
            self.assertEqual(subject.fingerprint(),before)
            self.assertTrue(all(not module._forward_hooks for module in subject.native.modules()))
        finally:
            subject.close()
