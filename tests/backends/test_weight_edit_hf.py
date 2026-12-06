"""Weight edits, sampling and template switches on tiny random torch models; no downloads."""
import math
import unittest
from tests.framework_support import ROOT
from tests.backends.test_framework_hf import AVAILABLE, tiny_subject

SKIP = 'optional tiny torch tier; no downloads allowed'
WORDS = ['[PAD]', '[UNK]', '[EOS]', 'A', 'B', 'signal', 'strength', 'habit', 'neutral', 'Focus', 'Choose', 'or', '2', '8',
         '1', '0', 'user', 'system', 'assistant', ':', '.', 'clean', '[', ']', 'think']
TEMPLATE = ("{% for m in messages %}{{ m['role'] + ': ' + m['content'] + ' ' }}{% endfor %}"
            "{% if add_generation_prompt %}assistant: {% if enable_thinking %}think {% endif %}{% endif %}")


def tiny_llama_subject(dtype='float32'):
    """A two-layer random Llama: its MLP output is a linear layer without bias, as in Qwen and Gemma."""
    import torch
    from transformers import LlamaConfig, LlamaForCausalLM, PreTrainedTokenizerFast
    from tokenizers import Tokenizer
    from tokenizers.models import WordLevel
    from tokenizers.pre_tokenizers import Whitespace
    from agentic_model_editing.backends.hf import HFSubject
    torch.manual_seed(0)
    tokenizer = Tokenizer(WordLevel({w: i for i, w in enumerate(WORDS)}, unk_token='[UNK]'))
    tokenizer.pre_tokenizer = Whitespace()
    tok = PreTrainedTokenizerFast(tokenizer_object=tokenizer, unk_token='[UNK]', pad_token='[PAD]', eos_token='[EOS]')
    tok.chat_template = TEMPLATE
    model = LlamaForCausalLM(LlamaConfig(vocab_size=len(WORDS), hidden_size=32, intermediate_size=48, num_hidden_layers=2,
                                         num_attention_heads=4, max_position_embeddings=128, bos_token_id=2, eos_token_id=2,
                                         pad_token_id=0))
    model.to(getattr(torch, dtype))
    return HFSubject('in-memory-tiny-llama', model=model, tokenizer=tok, dtype=dtype, device='cpu')


def direction(width, seed=1):
    return [math.sin(seed + 1.7 * i) for i in range(width)]


@unittest.skipUnless(AVAILABLE, SKIP)
class RemoveDirectionTests(unittest.TestCase):
    """The arithmetic on bare tensors, in the two dtypes the edit is used with."""
    def expected(self, matrix, vector, strength, columns):
        import torch
        unit = torch.tensor(vector, dtype=torch.float32)
        unit = unit / unit.norm()
        wide = matrix.float()
        along = unit @ wide
        index = torch.arange(matrix.shape[1]) if columns is None else torch.tensor(sorted(set(columns)))
        result = matrix.clone()
        result[:, index] = (wide[:, index] - strength * torch.outer(unit, along[index])).to(matrix.dtype)
        return result

    def test_apply_equals_the_formula_and_undo_is_bit_exact(self):
        import torch
        from agentic_model_editing.backends.hf import remove_direction, same_bits
        for dtype in (torch.float32, torch.bfloat16):
            for columns in ([3], [0, 5, 19], list(range(20)), None):
                with self.subTest(dtype=str(dtype), columns=columns):
                    torch.manual_seed(1)
                    matrix = torch.randn(8, 20).to(dtype)
                    original, vector = matrix.clone(), direction(8)
                    undo = remove_direction(matrix, None, vector, 6.0, columns)
                    self.assertTrue(same_bits(matrix, self.expected(original, vector, 6.0, columns)))
                    self.assertFalse(torch.equal(matrix, original))
                    self.assertEqual(matrix.dtype, dtype)
                    undo()
                    self.assertTrue(same_bits(matrix, original))

    def test_a_column_subset_touches_only_those_columns(self):
        import torch
        from agentic_model_editing.backends.hf import remove_direction, same_bits
        torch.manual_seed(2)
        matrix, bias = torch.randn(8, 20), torch.randn(8)
        original, original_bias = matrix.clone(), bias.clone()
        chosen, others = [2, 7, 11], [c for c in range(20) if c not in (2, 7, 11)]
        undo = remove_direction(matrix, bias, direction(8), 1.0, chosen)
        self.assertTrue(same_bits(matrix[:, others], original[:, others]))
        self.assertTrue(all(not torch.equal(matrix[:, c], original[:, c]) for c in chosen))
        self.assertTrue(same_bits(bias, original_bias))                      # a bias is left alone unless every column is edited
        unit = torch.tensor(direction(8)); unit = unit / unit.norm()
        self.assertLess(float((unit @ matrix[:, chosen]).abs().max()), 1e-5)   # strength 1 removes the component
        undo()
        self.assertTrue(same_bits(matrix, original))

    def test_every_column_also_edits_the_bias_and_restores_it(self):
        import torch
        from agentic_model_editing.backends.hf import remove_direction, same_bits
        for dtype in (torch.float32, torch.bfloat16):
            with self.subTest(dtype=str(dtype)):
                torch.manual_seed(3)
                matrix, bias, vector = torch.randn(8, 20).to(dtype), torch.randn(8).to(dtype), direction(8)
                original, original_bias = matrix.clone(), bias.clone()
                undo = remove_direction(matrix, bias, vector, 2.0, None)
                unit = torch.tensor(vector, dtype=torch.float32); unit = unit / unit.norm()
                wide = original_bias.float()
                self.assertTrue(same_bits(bias, (wide - 2.0 * unit * (unit @ wide)).to(dtype)))
                self.assertTrue(same_bits(matrix, self.expected(original, vector, 2.0, None)))
                undo()
                self.assertTrue(same_bits(matrix, original) and same_bits(bias, original_bias))

    def test_a_transposed_view_writes_the_stored_matrix(self):
        import torch
        from agentic_model_editing.backends.hf import remove_direction, same_bits
        torch.manual_seed(4)
        stored = torch.randn(20, 8)                    # the layout of GPT-2's Conv1D: [m, d_model]
        original, vector = stored.clone(), direction(8)
        undo = remove_direction(stored.t(), None, vector, 3.0, [1, 4])
        self.assertTrue(same_bits(stored.t().contiguous(), self.expected(original.t().contiguous(), vector, 3.0, [1, 4])))
        undo()
        self.assertTrue(same_bits(stored, original))

    def test_a_direction_that_vanishes_in_float32_is_refused_and_same_bits_is_strict(self):
        import torch
        from agentic_model_editing.backends.hf import remove_direction, same_bits
        matrix = torch.ones(4, 4)
        with self.assertRaisesRegex(ValueError, 'no finite unit direction'):
            remove_direction(matrix, None, [1e-30, 0., 0., 0.], 1.0, None)
        self.assertTrue(torch.equal(matrix, torch.ones(4, 4)))
        self.assertFalse(same_bits(torch.tensor([0.0]), torch.tensor([-0.0])))
        self.assertTrue(same_bits(torch.tensor([float('nan')]), torch.tensor([float('nan')])))
        self.assertFalse(same_bits(torch.zeros(2), torch.zeros(2, dtype=torch.bfloat16)))


@unittest.skipUnless(AVAILABLE, SKIP)
class SubjectWeightEditTests(unittest.TestCase):
    def test_linear_output_matrix_is_found_edited_and_restored(self):
        import torch
        from agentic_model_editing.backends.hf import find_mlp_output, same_bits
        for dtype in ('float32', 'bfloat16'):
            with self.subTest(dtype=dtype):
                subject = tiny_llama_subject(dtype)
                try:
                    name, module, transposed = find_mlp_output(subject.layers[1], subject.d_model)
                    self.assertEqual((name, transposed, tuple(module.weight.shape)), ('mlp.down_proj', False, (32, 48)))
                    weight = module.weight.data
                    original, baseline, vector = weight.clone(), subject.fingerprint(), direction(32)
                    before = subject.read_logits(['signal B strength 2 habit'], ['A', 'B'], exact=True)
                    edit = subject.edit_weights(1, vector, 6.0, [0, 9, 9, 3])
                    self.assertTrue(same_bits(weight, original))                 # building the edit writes nothing
                    self.assertEqual(edit.description['columns'], [0, 3, 9])
                    with subject.edited(edit):
                        unit = torch.tensor(vector, dtype=torch.float32); unit = unit / unit.norm()
                        wide = original.float()
                        expected = original.clone()
                        index = torch.tensor([0, 3, 9])
                        expected[:, index] = (wide[:, index] - 6.0 * torch.outer(unit, (unit @ wide)[index])).to(weight.dtype)
                        self.assertTrue(same_bits(weight, expected))
                        self.assertNotEqual(subject.fingerprint(), baseline)
                        self.assertNotEqual(subject.read_logits(['signal B strength 2 habit'], ['A', 'B'], exact=True), before)
                    self.assertTrue(same_bits(weight, original))
                    self.assertEqual(subject.fingerprint(), baseline)
                    self.assertEqual(subject.read_logits(['signal B strength 2 habit'], ['A', 'B'], exact=True), before)
                finally:
                    subject.close()

    def test_conv1d_is_edited_through_its_transpose_with_its_bias(self):
        import torch
        from agentic_model_editing.backends.hf import find_mlp_output, same_bits
        subject = tiny_subject()
        try:
            name, module, transposed = find_mlp_output(subject.layers[0], subject.d_model)
            self.assertEqual((name, transposed, tuple(module.weight.shape)), ('mlp.c_proj', True, (128, 32)))
            stored, bias = module.weight.data, module.bias.data
            torch.nn.init.normal_(module.bias)                                   # GPT-2 starts with a zero bias
            original, original_bias, vector = stored.clone(), bias.clone(), direction(32)
            unit = torch.tensor(vector, dtype=torch.float32); unit = unit / unit.norm()
            with subject.edited(subject.edit_weights(0, vector, 1.0, [5, 64])):
                changed = [row for row in range(128) if not torch.equal(stored[row], original[row])]
                self.assertEqual(changed, [5, 64])                               # hidden units are rows of the stored weight
                self.assertLess(float((stored[[5, 64]] @ unit).abs().max()), 1e-5)
                self.assertTrue(same_bits(bias, original_bias))
            self.assertTrue(same_bits(stored, original))
            with subject.edited(subject.edit_weights(0, vector, 1.0)):
                self.assertLess(float((stored @ unit).abs().max()), 1e-5)        # every hidden unit lost the direction
                self.assertLess(abs(float(bias @ unit)), 1e-5)
                self.assertFalse(torch.equal(bias, original_bias))
            self.assertTrue(same_bits(stored, original) and same_bits(bias, original_bias))
        finally:
            subject.close()

    def test_an_unrecognised_block_is_refused_with_what_was_found(self):
        import torch
        from agentic_model_editing.backends.hf import find_mlp_output
        subject = tiny_llama_subject()
        try:
            block = subject.layers[0]
            block.mlp.down_proj = torch.nn.Linear(48, 16, bias=False)            # wrong output width
            with self.assertRaisesRegex(ValueError, r'cannot locate the MLP output matrix.*\[32, m\].*mlp\.down_proj with weight shape \[16, 48\]'):
                subject.edit_weights(0, direction(32), 1.0)
            del block.mlp.down_proj
            with self.assertRaisesRegex(ValueError, 'weight edits are unsupported on this architecture'):
                find_mlp_output(block, 32)
            for bad, message in ((dict(columns=[48]), r'columns must be in \[0, 47\]'), (dict(vector=[1.] * 31), '32 finite numbers'),
                                 (dict(columns=[]), 'nonempty'), (dict(vector=[0.] * 32), 'all zeros'), (dict(layer=2), 'layer must be in')):
                with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, message):
                    subject.edit_weights(**dict(dict(layer=1, vector=direction(32), strength=1.0, columns=None), **bad))
        finally:
            subject.close()

    def test_weight_edits_stack_with_other_edits_and_restore_in_reverse(self):
        from agentic_model_editing.backends.hf import same_bits
        subject = tiny_llama_subject('bfloat16')
        try:
            weight = subject.layers[1].mlp.down_proj.weight.data
            original, baseline = weight.clone(), subject.fingerprint()
            first, second = subject.edit_weights(1, direction(32, 1), 6.0, [0, 1, 2]), subject.edit_weights(1, direction(32, 2), 6.0, [1, 2, 3])
            with subject.edited(subject.add_to_residual(0, direction(32, 3), 1.0), first, subject.set_system('Focus')):
                after_first = weight.clone()
                with subject.edited(second):
                    self.assertFalse(same_bits(weight, after_first))
                    self.assertEqual([e['op'] for e in subject.stack()], ['add', 'weights', 'system', 'weights'])
                    self.assertEqual(len(subject._weight_edits), 2)
                self.assertTrue(same_bits(weight, after_first))                  # the later edit undone first, exactly
                subject.generate(['signal B strength 2 habit'], max_new_tokens=2)
            self.assertTrue(same_bits(weight, original))
            self.assertEqual((subject.stack(), subject._weight_edits), ([], []))
            self.assertEqual(subject.fingerprint(), baseline)
            with subject.edited(subject.edit_weights(1, direction(32), 0.0, [0])):   # the neutral strength writes nothing
                self.assertTrue(same_bits(weight, original))
                self.assertEqual(subject._weight_edits, [])
        finally:
            subject.close()

    def test_the_fingerprint_cannot_miss_a_weight_edit_its_sample_does_not_see(self):
        from agentic_model_editing.backends.hf import sample_indices
        from agentic_model_editing.session import Session
        from agentic_model_editing.registry import get
        subject = tiny_llama_subject()
        try:
            weight = subject.layers[0].mlp.down_proj.weight
            sampled = {i % 48 for i in sample_indices(weight.numel())}
            hidden = [c for c in range(48) if c not in sampled][:1]
            self.assertTrue(hidden)                                              # a column none of the 64 sampled values lies in
            session = Session(subject, get('toy.habit').call())
            subject.push(subject.edit_weights(0, direction(32), 6.0, hidden))
            with self.assertRaisesRegex(RuntimeError, 'edit stack is not empty'):
                session.assert_baseline()
            self.assertNotEqual(subject.fingerprint(), session._baseline)       # by the list of applied weight edits
            leftover = subject._stack.pop()                                      # as if a tool forgot the edit and its undo
            with self.assertRaisesRegex(RuntimeError, 'baseline changed: weight_edits'):
                session.assert_baseline()
            subject._stack.append(leftover)
            subject.pop()
            session.assert_baseline()
        finally:
            subject.close()

    def test_checker_and_doctor_cover_the_weight_edit(self):
        from agentic_model_editing.checks import check_tool, check_backend
        from agentic_model_editing.doctor import doctor_subject
        for build in (tiny_subject, tiny_llama_subject):
            subject = build()
            try:
                with self.subTest(model=subject.name):
                    check_tool('weights.remove_direction', subject=subject).assert_ok()
                    report = check_backend('hf', subject=subject)
                    self.assertEqual(report.failures, [])
                    row = {r['name']: r for r in doctor_subject(subject)}['weight edit']
                    self.assertEqual(row['status'], 'PASS', row)
                    self.assertTrue(row['value']['full_tensor_restored'] and row['value']['fingerprint_changed_while_applied'])
                    self.assertEqual(row['value']['columns'], 48 if 'llama' in subject.name else 64)
            finally:
                subject.close()
        subject = tiny_llama_subject()
        try:
            for block in subject.layers:
                del block.mlp.down_proj
            row = {r['name']: r for r in doctor_subject(subject)}['weight edit']
            self.assertEqual(row['status'], 'SKIP')
            self.assertIn('cannot locate the MLP output matrix', row['value'])
        finally:
            subject.close()


@unittest.skipUnless(AVAILABLE, SKIP)
class SamplingTests(unittest.TestCase):
    PROMPTS = ['signal B strength 2 habit', 'A', 'B', 'signal A strength 8 neutral', 'Choose A or B']
    SAMPLING = {'do_sample': True, 'temperature': 1.5, 'top_k': 10, 'top_p': 0.95, 'seed': 3}

    def texts(self, subject, decoding, prompts=None, **kwargs):
        return [reply.text for reply in subject.generate(prompts or self.PROMPTS, max_new_tokens=8, decoding=decoding, **kwargs)]

    def test_seeded_sampling_repeats_and_depends_on_seed_and_prompts(self):
        import torch
        from agentic_model_editing.backends.hf import batch_seed
        subject = tiny_subject()
        try:
            first = self.texts(subject, self.SAMPLING)
            torch.manual_seed(999)                                               # the state left by other work does not matter
            self.assertEqual(self.texts(subject, self.SAMPLING), first)
            self.assertNotEqual(self.texts(subject, dict(self.SAMPLING, seed=4)), first)
            subject.batch_size = 1                                               # one prompt per batch: each reply depends on its own prompt only
            alone = self.texts(subject, self.SAMPLING)
            self.assertEqual(self.texts(subject, self.SAMPLING, prompts=self.PROMPTS[::-1]), alone[::-1])
            self.assertEqual(self.texts(subject, {k: v for k, v in self.SAMPLING.items() if k != 'seed'}),
                             self.texts(subject, dict(self.SAMPLING, seed=0)))  # sampling without a seed is seed 0
            self.assertEqual(batch_seed(3, ['a', 'b']), batch_seed(3, ['a', 'b']))
            self.assertEqual(len({batch_seed(3, ['a', 'b']), batch_seed(3, ['b', 'a']), batch_seed(3, ['ab']), batch_seed(4, ['a', 'b'])}), 4)
            self.assertLess(batch_seed(3, ['a']), 2 ** 64)
        finally:
            subject.close()

    def test_effective_decoding_records_the_seed_and_refuses_bad_values(self):
        subject = tiny_subject()
        try:
            self.assertEqual(subject.effective_decoding(), dict(do_sample=False, repetition_penalty=1., num_beams=1))
            self.assertEqual(subject.effective_decoding({'do_sample': True, 'temperature': 0.6})['seed'], 0)
            self.assertEqual(subject.effective_decoding({'do_sample': True, 'seed': 7})['seed'], 7)
            self.assertNotIn('seed', subject.effective_decoding({'repetition_penalty': 1.1}))
            used = subject.meter.used
            for bad in ({'do_sample': True, 'seed': 1.5}, {'seed': True}, {'presence_penalty': 'high'}, {'presence_penalty': float('nan')}):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    subject.generate(['A'], max_new_tokens=2, decoding=bad)
            self.assertEqual(subject.meter.used, used)                           # refused before a pass is charged
        finally:
            subject.close()

    def test_greedy_generation_passes_the_same_arguments_as_before(self):
        from unittest.mock import patch
        subject = tiny_subject()
        seen = []
        original = subject.native.generate
        def generate(**kwargs):
            seen.append(kwargs)
            return original(**kwargs)
        try:
            with patch.object(subject.native, 'generate', generate), patch('torch.manual_seed', side_effect=AssertionError('greedy decoding must not seed')):
                plain = self.texts(subject, None)
                self.assertEqual(self.texts(subject, {'seed': 5}), plain)        # a seed alone changes nothing
                self.assertEqual(self.texts(subject, {'presence_penalty': 0.0}), plain)
            for kwargs in seen:
                self.assertEqual(set(kwargs), {'input_ids', 'attention_mask', 'logits_processor', 'do_sample', 'repetition_penalty',
                                               'num_beams', 'generation_config', 'pad_token_id', 'eos_token_id'})
                self.assertEqual([type(p).__name__ for p in kwargs['logits_processor']], ['BiasProcessor'])
            with patch.object(subject.native, 'generate', generate):
                self.texts(subject, dict(self.SAMPLING, presence_penalty=1.5))
            self.assertEqual([type(p).__name__ for p in seen[-1]['logits_processor']], ['BiasProcessor', 'PresencePenalty'])
            self.assertFalse({'seed', 'presence_penalty'} & set(seen[-1]))      # the backend's own keys never reach the library
            self.assertEqual((seen[-1]['do_sample'], seen[-1]['temperature'], seen[-1]['top_k'], seen[-1]['top_p']), (True, 1.5, 10, 0.95))
        finally:
            subject.close()

    def test_presence_penalty_counts_generated_tokens_only(self):
        import torch
        from agentic_model_editing.backends.hf import PresencePenalty
        processor = PresencePenalty(prompt_length=2, penalty=1.5)
        scores = torch.zeros(2, 6)
        self.assertIs(processor(torch.tensor([[4, 5], [4, 5]]), scores), scores)         # nothing generated yet
        out = processor(torch.tensor([[4, 5, 1, 1, 3], [4, 5, 2, 0, 0]]), scores)
        self.assertEqual(out.tolist(), [[0., -1.5, 0., -1.5, 0., 0.], [-1.5, 0., -1.5, 0., 0., 0.]])   # once per token, prompt ids 4 and 5 spared
        self.assertEqual(scores.sum().item(), 0.)                                         # the input scores are not changed in place
        subject = tiny_subject()
        try:
            greedy = subject.generate(['A B'], max_new_tokens=8)[0]
            penalised = subject.generate(['A B'], max_new_tokens=8, decoding={'presence_penalty': 1000.})[0]
            ids = subject.tokenizer.encode(penalised.text, add_special_tokens=False)
            self.assertEqual(len(ids), len(set(ids)), penalised.text)                     # no token is produced twice
            self.assertEqual(penalised.text.split()[:1], greedy.text.split()[:1])         # the first token is not penalised
        finally:
            subject.close()

    def test_chat_template_arguments_are_merged_while_the_edit_is_applied(self):
        subject = tiny_llama_subject()
        try:
            baseline = subject.fingerprint()
            plain = subject._prompt('A')
            self.assertFalse(plain.endswith('think '))
            subject.chat_template_args = {'date_string': 'pinned'}
            with subject.edited(subject.set_chat_template({'enable_thinking': True})):
                self.assertEqual(subject.chat_template_args, {'date_string': 'pinned', 'enable_thinking': True})
                self.assertTrue(subject._prompt('A').endswith('assistant: think '))
                with subject.edited(subject.set_chat_template({'enable_thinking': False})):      # a baseline overrides one key
                    self.assertEqual(subject._prompt('A'), plain)
                    self.assertEqual(subject.chat_template_args['date_string'], 'pinned')
                self.assertTrue(subject._prompt('A').endswith('think '))
                lengths = {len(batch) for batch in subject._batches(['A', 'B'])}
                self.assertEqual(lengths, {2})
            self.assertEqual(subject.chat_template_args, {'date_string': 'pinned'})
            subject.chat_template_args = {}
            self.assertEqual(subject.fingerprint(), baseline)
        finally:
            subject.close()

    def test_a_problem_with_switches_runs_through_the_referee_on_a_tiny_model(self):
        from agentic_model_editing import Baseline, PassMeter
        from agentic_model_editing.registry import get
        from agentic_model_editing.runner import run_controls, _subject_record
        subject = tiny_llama_subject()
        subject.meter = PassMeter()
        subject.batch_size = 3
        try:
            problem = get('toy.habit').call()
            problem.items_by_split = {k: v[:6] for k, v in problem.items_by_split.items()}
            problem.max_new_tokens = 4
            problem.decoding = {'do_sample': True, 'temperature': 0.6, 'top_p': 0.95, 'top_k': 20, 'presence_penalty': 1.5, 'seed': 0}
            problem.chat_template = {'enable_thinking': True}
            problem.elicitors = {'rep1.1': Baseline(decoding={'repetition_penalty': 1.1}), 'brief': 'Focus',
                                 'think_off': {'chat_template': {'enable_thinking': False}}}
            policy = [{'tool': 'weights.remove_direction', 'args': {'vector': direction(32), 'layer': 1, 'strength': 6.0, 'columns': [0, 1, 2]}}]
            first = run_controls(subject, problem, policy, get('paired.three_number'), {}, 0, all_baselines=True)
            second = run_controls(subject, problem, policy, get('paired.three_number'), {}, 0, all_baselines=True)
            self.assertEqual(first, second)                                      # sampled arms repeat exactly
            self.assertEqual(set(first['all_baselines']['baselines']), {'rep1.1', 'brief', 'think_off'})
            self.assertEqual(first['controls']['placebo']['recipe']['policy'][0]['args']['columns'], [0, 1, 2])
            self.assertEqual(subject.stack(), [])
            record = _subject_record(subject, problem, {'backend': 'hf'})
            self.assertEqual(record['effective_decoding']['seed'], 0)
            self.assertEqual(record['effective_decoding']['presence_penalty'], 1.5)
            self.assertEqual(record['problem_chat_template'], {'enable_thinking': True})
            self.assertEqual(record['baseline_overrides']['rep1.1'], dict(decoding={'repetition_penalty': 1.1}, chat_template={}))
        finally:
            subject.close()


@unittest.skipUnless(AVAILABLE, SKIP)
class CountLengthsTests(unittest.TestCase):
    """examples/weight_edit_loops/count_lengths.py with a tokenizer saved from the tiny model."""
    def test_counts_are_the_lengths_the_backend_groups_prompts_by(self):
        from examples.weight_edit_loops.build_problem import user_message
        from examples.weight_edit_loops import count_lengths
        import json
        import tempfile
        from pathlib import Path
        subject = tiny_llama_subject()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                subject.tokenizer.save_pretrained(str(root / 'model'))
                rows = [dict(question='signal B strength 2 habit', answer='#### 1'), dict(question='Choose A or B', answer='#### 2')]
                (root / 'train.jsonl').write_text(''.join(json.dumps(row) + '\n' for row in rows))
                (root / 'test.jsonl').write_text(json.dumps(rows[1]) + '\n')
                code = count_lengths.main(['--model', str(root / 'model'), '--chat-template', '{"enable_thinking": true}',
                                           '--train', str(root / 'train.jsonl'), '--test', str(root / 'test.jsonl'), '--out', str(root / 'lengths.json')])
                self.assertEqual(code, 0)
                lengths = json.loads((root / 'lengths.json').read_text())
                self.assertEqual(set(lengths), {'gsm8k-train-0', 'gsm8k-train-1', 'gsm8k-test-0'})
                with subject.edited(subject.set_chat_template({'enable_thinking': True})):
                    for name, row in (('gsm8k-train-0', rows[0]), ('gsm8k-train-1', rows[1])):
                        prompt = [dict(role='user', content=user_message(row['question']))]
                        text = subject._prompt(prompt)
                        self.assertTrue(text.endswith('think '))
                        self.assertEqual(lengths[name], len(subject.tokenizer.encode(text, add_special_tokens=False)))
                off = count_lengths.count_lengths(subject.tokenizer, [dict(id='x', question='A')], {'enable_thinking': False})
                on = count_lengths.count_lengths(subject.tokenizer, [dict(id='x', question='A')], {'enable_thinking': True})
                self.assertEqual(on['x'], off['x'] + 1)
        finally:
            subject.close()


if __name__ == '__main__':
    unittest.main()
