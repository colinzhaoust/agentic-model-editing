"""Optional Hugging Face adapter. Importing this module does not import torch.

Next read reference.py for the public interface.
"""
import copy
import hashlib
import json
import math
import inspect
import warnings
from ..chat import messages_of
from ..subject import (Edit, EditStack, LayerReads, Reply, digest, hidden_state_layers, residual_arguments,
                       weight_arguments)


def dependencies():
    """Import optional model libraries lazily with an actionable installation error."""
    try:
        import torch
        import transformers
    except ImportError as exc:
        raise ImportError("Hugging Face backend needs the extra; from a clone of this repository: pip install -e '.[hf]'") from exc
    return torch, transformers


def find_layers(model):
    """Locate supported decoder layer collections without architecture-specific imports."""
    for path in ('model.layers', 'model.language_model.layers', 'language_model.model.layers',
                 'transformer.h', 'gpt_neox.layers'):
        node = model
        try:
            for part in path.split('.'):
                node = getattr(node, part)
            return node
        except AttributeError:
            continue
    raise ValueError('cannot locate decoder layers; supported layouts: model.layers, transformer.h, gpt_neox.layers')


# Where a decoder block keeps the linear map whose output is added to the residual stream: Llama, Mistral, Qwen
# and Gemma (mlp.down_proj), Phi (mlp.fc2), GPT-J and CodeGen (mlp.fc_out), GPT-2 and GPT-Neo (mlp.c_proj),
# GPT-NeoX (mlp.dense_4h_to_h) and LFM2 (feed_forward.w2).
MLP_PARENTS = ('mlp', 'feed_forward')
MLP_OUTPUTS = ('down_proj', 'fc2', 'fc_out', 'c_proj', 'dense_4h_to_h', 'w2')


def find_mlp_output(block, d_model):
    """Return (name, module, transposed) for the MLP output projection of one decoder block.

    The matrix to edit has shape [d_model, m]: column j is what hidden unit j writes to the residual stream.
    A linear layer stores it that way. GPT-2's Conv1D stores the transpose, [m, d_model]; `transposed` tells
    the caller to work on `weight.t()`, a view of the same memory. Anything else is refused.
    """
    seen = []
    for parent in MLP_PARENTS:
        for name in MLP_OUTPUTS:
            module = getattr(getattr(block, parent, None), name, None)
            weight = getattr(module, 'weight', None)
            if weight is None:
                continue
            transposed = type(module).__name__ == 'Conv1D'
            shape = list(weight.shape)[::-1] if transposed else list(weight.shape)
            if len(shape) == 2 and shape[0] == d_model:
                return f'{parent}.{name}', module, transposed
            seen.append(f'{parent}.{name} with weight shape {list(weight.shape)}')
    raise ValueError(f'cannot locate the MLP output matrix of {type(block).__name__}: no 2-D weight of shape '
                     f'[{d_model}, m] under ' + ', '.join(f'{p}.{n}' for p in MLP_PARENTS for n in MLP_OUTPUTS)
                     + ('; found ' + '; '.join(seen) if seen else '') + '; weight edits are unsupported on this architecture')


def same_bits(a, b):
    """Whether two tensors hold the same bytes: unlike torch.equal, -0.0 differs from 0.0 and NaN equals itself."""
    torch, _ = dependencies()
    return a.shape == b.shape and a.dtype == b.dtype and bool(torch.equal(a.contiguous().view(torch.uint8), b.contiguous().view(torch.uint8)))


def remove_direction(matrix, bias, vector, strength, columns=None):
    """Remove a direction from columns of a [d_model, m] matrix in place; return the undo callback.

    With u = vector / ||vector|| in float32, Wf = W.float() and w = u @ Wf, the chosen columns become
    (Wf[:, idx] - strength * outer(u, w[idx])).to(W.dtype); idx is `columns`, or every column when it is None.
    Only then, and only if there is a bias b, b becomes b - strength * u * (u @ b). The original values are
    kept in their own dtype and undo writes them back, then checks that the bytes are the saved ones.
    """
    torch, _ = dependencies()
    with torch.no_grad():
        unit = torch.tensor(vector, dtype=torch.float32, device=matrix.device)
        unit = unit / unit.norm()
        if not bool(torch.isfinite(unit).all()):
            raise ValueError('vector has no finite unit direction in float32; rescale it')
        index = torch.arange(matrix.shape[1], device=matrix.device) if columns is None else \
            torch.tensor(columns, dtype=torch.long, device=matrix.device)
        wide = matrix.float().contiguous()      # a transposed view is laid out as [d_model, m] first
        along = unit @ wide
        saved = matrix.index_select(1, index).clone()
        matrix.index_copy_(1, index, (wide[:, index] - strength * torch.outer(unit, along[index])).to(matrix.dtype))
        saved_bias = None
        if columns is None and bias is not None:
            saved_bias = bias.clone()
            wide_bias = bias.float()
            bias.copy_((wide_bias - strength * unit * (unit @ wide_bias)).to(bias.dtype))

    def undo():
        with torch.no_grad():
            matrix.index_copy_(1, index, saved)
            if saved_bias is not None:
                bias.copy_(saved_bias)
            if not same_bits(matrix.index_select(1, index), saved) or (saved_bias is not None and not same_bits(bias, saved_bias)):
                raise RuntimeError('weight edit was not restored exactly; reload the model before another run')
    return undo


class PresencePenalty:
    """A logits processor: lower by a constant the score of every token id this reply has already produced.

    Only generated tokens count; the prompt (and a reply prefix, which is part of it) is skipped. As a logits
    processor it acts on raw scores, before temperature, top-k and top-p.
    """
    def __init__(self, prompt_length, penalty):
        self.prompt_length, self.penalty = prompt_length, penalty

    def __call__(self, input_ids, scores):
        torch, _ = dependencies()
        generated = input_ids[:, self.prompt_length:]
        if not generated.shape[1]:
            return scores
        seen = torch.zeros_like(scores, dtype=torch.bool).scatter_(1, generated, True)
        return scores - seen.to(scores.dtype) * self.penalty


def batch_seed(seed, texts):
    """Derive a 64-bit seed from the run's seed and the rendered prompts of one batch, in order."""
    state = hashlib.sha256(str(seed).encode())
    for text in texts:
        state.update(b'\x00' + text.encode('utf-8'))
    return int.from_bytes(state.digest()[:8], 'big')


class HFSubject(EditStack):
    """A local Hugging Face model with reversible hooks and bounded batching."""
    backend = 'hf'
    runtime_libraries = ('torch', 'transformers', 'tokenizers')

    def record_config(self):
        """Effective generation settings for portable result records."""
        return dict(dtype=self.dtype, device=str(next(self.native.parameters()).device),
                    decoding=self.decoding, chat=self.chat, chat_template_args=self.chat_template_args,
                    batch_size=self.batch_size, eos_token_ids=self.eos_ids())

    def __init__(self, model_id_or_dir, dtype='bfloat16', device='auto', revision=None, chat=True,
                 meter=None, model=None, tokenizer=None, decoding=None, chat_template_args=None,
                 batch_size=16, local_files_only=True, model_name=None):
        torch, transformers = dependencies()
        self.name, self.revision, self.chat = str(model_id_or_dir), revision, chat
        self.model_name = model_name
        self._init_stack(meter)
        if type(batch_size) is not int or batch_size < 1:
            raise ValueError('batch_size must be a positive integer')
        self.batch_size = batch_size
        self.chat_template_args = dict(chat_template_args or {})
        self.dtype, self.device = dtype, device
        self._injected = model is not None
        self._original_training = [(m, m.training) for m in model.modules()] if model is not None else []
        self._original_device = next(model.parameters()).device if model is not None else None
        self.decoding = dict(do_sample=False, repetition_penalty=1., num_beams=1)
        self.decoding.update(decoding or {})
        if self.decoding.get('num_return_sequences', 1) != 1:
            raise ValueError('decoding.num_return_sequences must be 1')
        if 'max_new_tokens' in self.decoding:
            raise ValueError('pass max_new_tokens to generate, not decoding')
        self.effective_decoding()       # refuse a bad seed or presence penalty in the subject's own settings
        if device == 'auto':
            device = 'cuda' if torch.cuda.is_available() else 'cpu'
        if not hasattr(torch, dtype) or not isinstance(getattr(torch, dtype), torch.dtype):
            raise ValueError(f'unknown torch dtype {dtype}')
        self.native = model if model is not None else load_model(
            transformers, model_id_or_dir, revision, getattr(torch, dtype), local_files_only)
        # Injected models retain their precision. Loading never round-trips through another dtype.
        self.tokenizer = copy.deepcopy(tokenizer) if tokenizer is not None else transformers.AutoTokenizer.from_pretrained(model_id_or_dir, revision=revision, local_files_only=local_files_only)
        self.tokenizer.padding_side = 'left'
        if self.tokenizer.pad_token_id is None:
            if self.tokenizer.eos_token_id is None:
                raise ValueError('tokenizer needs a pad or eos token; set one before constructing HFSubject')
            self.tokenizer.pad_token = self.tokenizer.eos_token
        if chat and not self.tokenizer.chat_template:
            raise ValueError('tokenizer has no chat template; set chat=False or provide tokenizer.chat_template')
        from ..records import model_identity
        identity = model_identity(model_id_or_dir, model_name, getattr(self.native.config, '_commit_hash', None) or revision)
        self.name, self.revision = identity['model_name'], identity['model_revision']
        self.layers = find_layers(self.native)
        config = getattr(self.native.config, 'text_config', None) or self.native.config
        self.n_layers = len(self.layers)
        self.d_model = getattr(config, 'hidden_size', getattr(config, 'n_embd', None))
        self.n_heads = getattr(config, 'num_attention_heads', getattr(config, 'n_head', None))
        if not self.d_model or not self.n_heads:
            raise ValueError('model config must expose hidden_size and num_attention_heads')
        self._biases = []
        self._weight_edits = []
        self.native.to(device).eval()

    def _prompt(self, prompt):
        if self.chat:
            messages = messages_of(prompt)
            if self.system:
                if messages[0]['role'] == 'system':
                    messages[0]['content'] += '\n\n' + self.system
                else:
                    messages.insert(0, dict(role='system', content=self.system))
            text = self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, **self.chat_template_args)
        else:
            if not isinstance(prompt, str):
                raise ValueError('message lists require chat=True')
            text = (self.system + '\n' if self.system else '') + prompt
        return text + self.reply_prefix

    def date_record(self, prompt='Hello'):
        """Record the effective template date and warn when it is not pinned."""
        import re
        text = self._prompt(prompt)
        match = re.search(r'(?im)^.*(?:today date:|current date:).*$', text)
        match = match or re.search(r'(?im)^.*date:.*$', text)
        pinned = self.chat_template_args.get('date_string')
        warning = None
        if match and not pinned:
            warning = ('Unpinned template date has been seen to move behaviour from one day to the next; '
                       'pass --date "10 Nov 2026" to ame run, or set chat_template_args: {"date_string": "10 Nov 2026"} '
                       'in subject configuration.')
            warnings.warn(warning, UserWarning)
        return dict(date_string=pinned or (match.group(0).split(':', 1)[-1].strip() if match else None),
                    date_line=match.group(0) if match else None, date_pinned=bool(pinned), warning=warning)

    def _encode(self, prompts):
        encoded = self.tokenizer([self._prompt(p) for p in prompts], padding=True, return_tensors='pt', add_special_tokens=not self.chat)
        device = next(self.native.parameters()).device
        return {key: value.to(device) for key, value in encoded.items() if key in ('input_ids', 'attention_mask')}

    def _token(self, text):
        ids = self.tokenizer.encode(text, add_special_tokens=False)
        if len(ids) != 1:
            raise ValueError(f'token {text!r} encodes to {len(ids)} tokens; use a single-token string')
        return ids[0]

    def add_to_residual(self, layer, vector, scale, relative=False):
        """Add a vector through the general residual primitive."""
        return self.edit_residual(layer, 'add', vector, scale, relative)

    def edit_residual(self, layer, op, vector, value=None, relative=False, scope='all'):
        """Install a reversible activation-dependent directional transform."""
        residual_arguments(self, layer, op, vector, value)
        if scope not in ('all', 'generated'):
            raise ValueError('scope must be all or generated')
        def apply():
            torch, _ = dependencies()
            last_batch = [None]
            def hook(module, inputs, output):
                marker = getattr(self, '_generation_batch', None)
                prefill = marker is not last_batch[0]
                last_batch[0] = marker
                if scope == 'generated' and (marker is None or prefill):
                    return output
                x = output[0] if isinstance(output, tuple) else output
                # Norms use float32 so bf16 epsilon cannot swallow a short direction.
                vec = torch.tensor(vector, dtype=torch.float32, device=x.device)
                norm = vec.norm().clamp_min(1e-30)
                unit = vec / norm
                if op == 'add':
                    delta = vec * value
                    if relative:
                        delta = delta / norm * x.float().norm(dim=-1, keepdim=True)
                else:
                    along = (x.float() * unit).sum(dim=-1, keepdim=True)
                    target = along * 0 if op == 'project_out' else along * value if op == 'scale_along' else along.clamp(*value)
                    delta = (target - along) * unit
                changed = x + delta.to(x.dtype)
                return (changed,) + output[1:] if isinstance(output, tuple) else changed
            handle = self.layers[layer].register_forward_hook(hook)
            return handle.remove
        return Edit(dict(op=op, layer=layer, vector=list(vector), value=value, relative=relative), apply)

    def scale_head(self, layer, head, factor):
        """Create an edit that multiplies one attention head by factor."""
        self._layer(layer)
        if type(head) is not int or not 0 <= head < self.n_heads:
            raise ValueError(f'head must be in [0, {self.n_heads - 1}]')
        block, projection = self.layers[layer], None
        for attn_name, proj_name in (('self_attn', 'o_proj'), ('attn', 'c_proj'), ('attention', 'dense')):
            attention = getattr(block, attn_name, None)
            if attention is not None and hasattr(attention, proj_name):
                projection = getattr(attention, proj_name)
                break
        if projection is None:
            raise ValueError('head.scale supports Llama/Mistral/Qwen o_proj, GPT-2 c_proj and GPT-NeoX dense attention; this layer is unsupported')
        def apply():
            def prehook(module, inputs):
                x = inputs[0]
                if x.shape[-1] % self.n_heads:
                    raise ValueError('attention projection width is not divisible by n_heads; architecture unsupported')
                heads = x.reshape(*x.shape[:-1], self.n_heads, x.shape[-1]//self.n_heads).clone()
                heads[..., head, :] *= factor
                return (heads.reshape_as(x),) + inputs[1:]
            handle = projection.register_forward_pre_hook(prehook)
            return handle.remove
        return Edit(dict(op='head', layer=layer, head=head, factor=factor), apply)

    def bias_logits(self, biases):
        """Create an edit adding fixed next-token biases."""
        ids = {self._token(token): bias for token, bias in biases.items()}
        def apply():
            self._biases.append(ids)
            return lambda: self._biases.pop()
        return Edit(dict(op='bias', biases=dict(biases)), apply)

    def edit_weights(self, layer, vector, strength, columns=None):
        """Create an edit removing a direction from columns of a layer's MLP output matrix; see remove_direction.

        The weights change in place while the edit is on the stack, for every input. The edit is listed in the
        fingerprint for as long as it is applied, so a matrix that was not restored cannot pass for the baseline
        even when the fingerprint's 64 sampled values miss the edited columns. Strength 0 writes nothing.
        """
        self._layer(layer)
        name, module, transposed = find_mlp_output(self.layers[layer], self.d_model)
        width = module.weight.shape[0 if transposed else 1]
        chosen = weight_arguments(self, layer, vector, strength, columns, width)
        def apply():
            if strength == 0:
                return lambda: None
            matrix = module.weight.data.t() if transposed else module.weight.data
            bias = module.bias.data if getattr(module, 'bias', None) is not None else None
            restore = remove_direction(matrix, bias, vector, strength, chosen)
            entry = dict(layer=layer, module=name, columns=width if chosen is None else len(chosen), strength=strength)
            self._weight_edits.append(entry)
            def undo():
                restore()
                self._weight_edits.remove(entry)
            return undo
        return Edit(dict(op='weights', layer=layer, module=name, vector=list(vector), strength=strength, columns=chosen), apply)

    def effective_decoding(self, decoding=None):
        """The decoding of one generate call: the subject's settings, then the call's.

        Two keys are the backend's own and never reach the library: `presence_penalty` (see PresencePenalty)
        and `seed`. Sampling without a seed uses seed 0, and the returned settings say so.
        """
        options = dict(self.decoding)
        options.update(decoding or {})
        if options.get('do_sample') and options.get('seed') is None:
            options['seed'] = 0
        seed, presence = options.get('seed'), options.get('presence_penalty')
        if seed is not None and type(seed) is not int:
            raise ValueError('decoding.seed must be an integer')
        if presence is not None and (type(presence) not in (int, float) or not math.isfinite(presence)):
            raise ValueError('decoding.presence_penalty must be a finite number')
        return options

    def _biased(self, scores):
        scores = scores.clone()
        for biases in self._biases:
            for token, bias in biases.items():
                scores[..., token] += bias
        return scores

    def eos_ids(self):
        """Union model, tokenizer and recognizable chat end-of-turn token ids."""
        ids = set()
        for value in (self.native.generation_config.eos_token_id, self.tokenizer.eos_token_id):
            if value is not None:
                ids.update(value if isinstance(value, (list, tuple)) else [value])
        template = self.tokenizer.chat_template or ''
        for token in ('<end_of_turn>', '<|eot_id|>', '<|im_end|>', '<|end|>'):
            if token in template and token in self.tokenizer.get_vocab():
                ids.add(self.tokenizer.convert_tokens_to_ids(token))
        return sorted(ids)

    def _batches(self, prompts, exact=False):
        buckets = {}
        for i, prompt in enumerate(prompts):
            length = len(self.tokenizer.encode(self._prompt(prompt), add_special_tokens=not self.chat))
            buckets.setdefault(length, []).append(i)
        size = 1 if exact else self.batch_size
        for bucket in buckets.values():
            for start in range(0, len(bucket), size):
                yield bucket[start:start+size]

    def generate(self, prompts, max_new_tokens=64, decoding=None, stop=(), on_reply=None):
        """Generate in bounded equal-length batches, charging one public pass.

        When `do_sample` is on, torch is seeded before every batch from `seed` and that batch's rendered
        prompts (batch_seed), so a rerun gives the same replies and two arms with the same prompts draw the
        same random numbers. This sets the process-wide torch generator. Greedy decoding is not seeded.
        """
        if max_new_tokens < 1:
            raise ValueError('max_new_tokens must be positive')
        torch, transformers = dependencies()
        self.effective_decoding(decoding)       # refuse a bad seed or penalty before the pass is charged
        self.meter.charge('generate', len(prompts))
        replies = [None] * len(prompts)
        subject = self
        class BiasProcessor:
            def __call__(self, input_ids, scores):
                return subject._biased(scores)
        eos_ids = self.eos_ids()
        with torch.no_grad():
            for indices in self._batches(prompts):
                encoded = self._encode([prompts[i] for i in indices])
                options = self.effective_decoding(decoding)
                seed, presence = options.pop('seed', None), options.pop('presence_penalty', None)
                options.pop('max_length', None)
                processors = [BiasProcessor()]
                if presence:
                    processors.append(PresencePenalty(encoded['input_ids'].shape[1], presence))
                if options.get('do_sample'):
                    torch.manual_seed(batch_seed(seed, [self._prompt(prompts[i]) for i in indices]))
                generation_config = copy.deepcopy(self.native.generation_config)
                generation_config.max_new_tokens = max_new_tokens
                generation_config.max_length = None
                options.update(generation_config=generation_config, pad_token_id=self.tokenizer.pad_token_id,
                               eos_token_id=eos_ids or None)
                self._generation_batch = object()
                try:
                    output = self.native.generate(**encoded, logits_processor=transformers.LogitsProcessorList(processors), **options)
                finally:
                    self._generation_batch = None
                rows = output[:, encoded['input_ids'].shape[1]:].tolist()
                for i, tokens in zip(indices, rows):
                    finish = 'length'
                    endings = [j for j, token in enumerate(tokens) if token in eos_ids]
                    if endings:
                        tokens = tokens[:endings[0]+1]
                        finish = 'eos'
                    text = self.reply_prefix + self.tokenizer.decode(tokens, skip_special_tokens=True)
                    stops = [text.index(t) for t in stop if t and t in text]
                    if stops:
                        text, finish = text[:min(stops)], 'stop_string'
                    replies[i] = Reply(text, finish, len(tokens))
                    if on_reply:
                        on_reply(i, replies[i])
        return replies

    def read_residual(self, prompts, layer, position='last', exact=False):
        """Read last-position activations in equal-length buckets; exact uses singletons."""
        self._layer(layer)
        if position != 'last':
            raise ValueError("position must be 'last'")
        torch, _ = dependencies()
        self.meter.charge('read_residual', len(prompts))
        rows = [None] * len(prompts)
        captured = []
        def hook(module, inputs, output):
            x = output[0] if isinstance(output, tuple) else output
            captured.extend(x[:, -1, :].detach().float().cpu().tolist())
        handle = self.layers[layer].register_forward_hook(hook)
        try:
            with torch.no_grad():
                for indices in self._batches(prompts, exact):
                    captured.clear()
                    self.native(**self._encode([prompts[i] for i in indices]), use_cache=False)
                    for i, row in zip(indices, captured):
                        rows[i] = row
        finally:
            handle.remove()
        return rows

    def read_hidden_state(self, prompts, layer):
        """Read what Hugging Face calls ``hidden_states[layer]`` at the last token.

        Index 1 is the output of block 0; index ``n_layers`` is the output of the last block after the
        final norm. The value is captured with one temporary hook, removed before returning.

        The library's own hidden-state output flag is avoided on purpose. Recent transformers
        versions (seen with 5.17) install capture hooks on every block and attention module the first
        time that flag is used and leave them in place, so the model's hook state differs for the rest
        of the process. The session's baseline check found this on a real model.
        """
        if type(layer) is not int or not 1 <= layer <= self.n_layers:
            raise ValueError('hidden-state layer must be in [1, n_layers]')
        torch, _ = dependencies()
        module = self.layers[layer - 1] if layer < self.n_layers else self._final_norm()
        self.meter.charge('read_hidden_state', len(prompts))
        rows = [None] * len(prompts)
        captured = []

        def hook(_module, _inputs, output):
            x = output[0] if isinstance(output, tuple) else output
            captured.extend(x[:, -1, :].detach().float().cpu().tolist())

        handle = module.register_forward_hook(hook)
        try:
            with torch.no_grad():
                for indices in self._batches(prompts):
                    captured.clear()
                    self.native(**self._encode([prompts[i] for i in indices]), use_cache=False)
                    for i, row in zip(indices, captured):
                        rows[i] = row
        finally:
            handle.remove()
        return rows

    def read_hidden_states(self, prompts, layers):
        """Read ``hidden_states[layer]`` at the last token for several layers in one forward per batch.

        Every requested layer gets its own temporary hook on the module ``read_hidden_state`` hooks for
        it (block ``layer - 1``, or the final norm for ``n_layers``), all installed for the same
        forward and removed before returning, so the call is one pass and each layer holds exactly what
        its single read returns for the same prompts. Vectors are cast to float32 and kept in one flat
        float32 array per layer (``LayerReads``), not as lists of Python floats: 868 conversations at 28
        layers of 3,072 channels are about 300 MB this way and several gigabytes as lists.
        """
        layers = hidden_state_layers(self, layers)
        torch, _ = dependencies()
        modules = {layer: self.layers[layer - 1] if layer < self.n_layers else self._final_norm() for layer in layers}
        self.meter.charge('read_hidden_states', len(prompts))
        reads = LayerReads(layers, len(prompts), self.d_model, 'f')
        captured, handles = {}, []

        def capture(layer):
            def hook(_module, _inputs, output):
                x = output[0] if isinstance(output, tuple) else output
                captured[layer] = x[:, -1, :].detach().float().cpu()
            return hook

        try:
            for layer, module in modules.items():
                handles.append(module.register_forward_hook(capture(layer)))
            with torch.no_grad():
                for indices in self._batches(prompts):
                    captured.clear()
                    self.native(**self._encode([prompts[i] for i in indices]), use_cache=False)
                    for layer in layers:
                        for i, row in zip(indices, captured[layer].tolist()):
                            reads.put(layer, i, row)
        finally:
            for handle in handles:
                handle.remove()
        return reads

    def _final_norm(self):
        """Return the norm applied after the last block, for ``hidden_states[n_layers]``."""
        for path in ('model.norm', 'model.language_model.norm', 'language_model.model.norm',
                     'transformer.ln_f', 'gpt_neox.final_layer_norm'):
            node = self.native
            try:
                for part in path.split('.'):
                    node = getattr(node, part)
                return node
            except AttributeError:
                continue
        raise ValueError('cannot locate the final norm; read a layer below n_layers on this architecture')

    def read_logits(self, prompts, tokens, exact=False):
        """Read requested logits without mixed-length padding, charging one pass."""
        ids = [self._token(t) for t in tokens]
        torch, _ = dependencies()
        self.meter.charge('read_logits', len(prompts))
        rows = [None] * len(prompts)
        with torch.no_grad():
            for indices in self._batches(prompts, exact):
                scores = self._biased(self.native(**self._encode([prompts[i] for i in indices]), use_cache=False).logits[:, -1, :])
                for i, row in zip(indices, scores[:, ids].float().cpu().tolist()):
                    rows[i] = dict(zip(tokens, row))
        return rows

    def close(self):
        """Remove edits and restore an injected model's device and training flags."""
        try:
            self.clear()
        finally:
            if self._injected:
                self.native.to(self._original_device)
                for module, training in self._original_training:
                    module.training = training

    def fingerprint(self):
        """Hash observable model state to detect incomplete restoration."""
        return digest(self._fingerprint_state())

    def _fingerprint_state(self):
        """Hash observable model state to detect incomplete restoration."""
        torch, _ = dependencies()
        tensors = []
        with torch.no_grad():
            attributes = [(f'{name}.{key}', value) for name, module in self.native.named_modules()
                          for key, value in vars(module).items() if isinstance(value, torch.Tensor)
                          and key not in module._parameters and key not in module._buffers]
            for kind, entries in [('parameter', self.native.named_parameters()), ('buffer', self.native.named_buffers()), ('attribute', attributes)]:
                for name, tensor in entries:
                    flat = tensor.detach().reshape(-1)
                    # Up to 64 evenly spaced values, sampled BEFORE any dtype conversion.
                    if flat.numel():
                        indices = torch.tensor(sample_indices(flat.numel()), device=flat.device, dtype=torch.long)
                        sample = flat[indices].contiguous().view(torch.uint8).cpu().tolist()
                    else:
                        sample = []
                    tensors.append((kind, name, list(tensor.shape), str(tensor.dtype), sample))
        hooks = [(name, key, [(str(k), id(fn)) for k, fn in getattr(module, key).items()])
                 for name, module in self.native.named_modules()
                 for key in ('_forward_hooks', '_forward_pre_hooks', '_backward_hooks')]
        tok = self.tokenizer
        settings = {k: getattr(tok, k, None) for k in ('padding_side', 'truncation_side', 'pad_token_id', 'eos_token_id',
                    'pad_token', 'bos_token_id', 'unk_token_id', 'chat_template', 'model_max_length', 'clean_up_tokenization_spaces')}
        settings['added_vocab'] = tok.get_added_vocab()
        return dict(tensors=tensors, hooks=hooks, tokenizer=settings, system=self.system,
                           prefix=self.reply_prefix, biases=self._biases, decoding=self.decoding, chat=self.chat,
                           training=[(n, m.training) for n, m in self.native.named_modules()],
                           methods=[(n, id(getattr(m.forward, '__func__', m.forward))) for n, m in self.native.named_modules()],
                           generation=self.native.generation_config.to_dict(), config=self.native.config.to_dict(),
                           chat_template_args=self.chat_template_args, batch_size=self.batch_size,
                           weight_edits=[dict(entry) for entry in self._weight_edits])


def sample_indices(numel, count=64):
    """Return in-range evenly spaced integer indices without float rounding."""
    k = min(numel, count)
    return [i * (numel - 1) // max(k - 1, 1) for i in range(k)]


def load_model(transformers, path, revision, dtype, local_files_only):
    """Use dtype on releases that declare it; older releases use torch_dtype."""
    parameters = inspect.signature(transformers.PreTrainedModel.from_pretrained).parameters
    common = dict(revision=revision, local_files_only=local_files_only)
    if 'torch_dtype' in parameters and 'dtype' not in parameters:
        return transformers.AutoModelForCausalLM.from_pretrained(path, torch_dtype=dtype, **common)
    try:
        return transformers.AutoModelForCausalLM.from_pretrained(path, dtype=dtype, **common)
    except TypeError as exc:
        if 'dtype' not in str(exc) or 'unexpected keyword' not in str(exc):
            raise
        return transformers.AutoModelForCausalLM.from_pretrained(path, torch_dtype=dtype, **common)
