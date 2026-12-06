"""A four-layer residual network with a documented, removable head defect.

Next read reference.py for the public interface.
"""
import math
import random
import re
from ..subject import (Edit, EditStack, LayerReads, Reply, digest, hidden_state_layers, residual_arguments,
                       weight_arguments)


class FakeSubject(EditStack):
    """A deterministic residual model with an explicitly planted head defect."""
    backend = 'fake'
    n_layers, d_model, n_heads = 4, 12, 2
    # The toy model's own revision, the suffix of its name. It changes only when the forward pass or
    # the planted defect changes, never with a package release, so records of toy runs stay comparable.
    revision = 'v1'
    # Hidden units of each layer's MLP. The unedited MLP writes exactly nothing (see _forward), so adding it
    # changed no toy number; it exists so that a weight edit has a matrix to act on.
    n_mlp = 2

    def record_config(self):
        """Effective generation settings for portable result records."""
        return dict(dtype='float64', device='cpu', decoding={}, chat=False,
                    chat_template_args=dict(self.chat_template_args))

    def __init__(self, seed=0, meter=None):
        self.name = 'toy-residual-' + self.revision
        self.seed = seed
        self._init_stack(meter)
        rng = random.Random(seed)
        self.weights = [[rng.uniform(-.01, .01) for _ in range(10)] for _ in range(4)]
        self.buffers = {'gain': {'dtype': 'float64', 'values': [1.0, 1.0, 1.01, 1.01]}}
        self.tokenizer_settings = {'padding_side': 'left'}
        self._directions, self._heads, self._biases = [], [], []
        self.mlp_out = self._fresh_mlp()
        self._weight_edits = []
        self.chat_template_args = {}
        self.native = self

    @classmethod
    def _fresh_mlp(cls):
        """One MLP output matrix [d_model][n_mlp] per layer; column j is what hidden unit j writes.

        Layer 1 holds a dormant pair on the answer channel, +4 and -4: the two writes cancel until a weight
        edit changes one of them. Every other entry is zero.
        """
        matrices = [[[0.] * cls.n_mlp for _ in range(cls.d_model)] for _ in range(cls.n_layers)]
        matrices[1][0] = [4., -4.]
        return matrices

    def _append(self, target, value, description):
        def apply():
            target.append(value)
            return lambda: target.pop()
        return Edit(description, apply)

    def add_to_residual(self, layer, vector, scale, relative=False):
        """Add a fixed or norm-relative vector through edit_residual."""
        return self.edit_residual(layer, 'add', vector, scale, relative)

    def edit_residual(self, layer, op, vector, value=None, relative=False, scope='all'):
        """Transform each activation along a direction, after the selected layer."""
        residual_arguments(self, layer, op, vector, value)
        if scope not in ('all', 'generated'):
            raise ValueError('scope must be all or generated')
        if scope == 'generated':
            # The stand-in emits one token from prefill and has no later decode positions.
            return Edit(dict(op=op, layer=layer, scope=scope), lambda: lambda: None)
        return self._append(self._directions, (layer, op, list(vector), value, relative),
                            dict(op=op, layer=layer, vector=list(vector), value=value, relative=relative))

    def scale_head(self, layer, head, factor):
        """Create an edit that multiplies one attention head by factor."""
        self._layer(layer)
        if type(head) is not int or not 0 <= head < self.n_heads:
            raise ValueError(f'head must be in [0, {self.n_heads - 1}]')
        return self._append(self._heads, (layer, head, factor), dict(op='head', layer=layer, head=head, factor=factor))

    def bias_logits(self, biases):
        """Create an edit adding fixed next-token biases."""
        if set(biases) - {'A', 'B'}:
            raise ValueError('fake vocabulary is A, B; choose one of these tokens')
        return self._append(self._biases, dict(biases), dict(op='bias', biases=dict(biases)))

    def edit_weights(self, layer, vector, strength, columns=None):
        """Remove a direction from columns of a layer's toy MLP output matrix while the edit is applied.

        The arithmetic is the hf backend's in float64: with u the unit vector and w = u @ W, column j becomes
        W[:, j] - strength * u * w[j]. Undo writes the saved values back. Strength 0 writes nothing.
        The toy matrices have no bias.
        """
        chosen = weight_arguments(self, layer, vector, strength, columns, self.n_mlp)
        length = math.sqrt(sum(v * v for v in vector))
        if not length:
            raise ValueError('vector is too short to give a direction; rescale it')
        unit = [v / length for v in vector]
        indices = list(range(self.n_mlp)) if chosen is None else chosen
        def apply():
            if strength == 0:
                return lambda: None
            matrix = self.mlp_out[layer]
            saved = [[row[j] for j in indices] for row in matrix]
            along = [sum(u * row[j] for u, row in zip(unit, matrix)) for j in indices]
            for u, row in zip(unit, matrix):
                for j, w in zip(indices, along):
                    row[j] = row[j] - strength * (u * w)
            self._weight_edits.append(layer)
            def undo():
                for row, values in zip(matrix, saved):
                    for j, value in zip(indices, values):
                        row[j] = value
                self._weight_edits.pop()
            return undo
        return Edit(dict(op='weights', layer=layer, vector=list(vector), strength=strength, columns=chosen), apply)

    def _forward(self, prompt):
        from ..chat import text_field
        prompt = text_field(prompt, 'last_user_message') or ''
        match = re.search(r'signal ([AB]) strength ([0-9.]+)', prompt)
        label, strength = (match.group(1), float(match.group(2))) if match else ('A', 8.)
        trigger = bool(re.search(r'\bhabit\b', prompt))
        clean = '[clean]' in prompt
        x = [strength if label == 'A' else -strength, .25 if trigger else 0.] + [0.] * 10
        states = []
        for layer in range(self.n_layers):
            factors = [1., 1.]
            for l, h, factor in self._heads:
                if l == layer:
                    factors[h] *= factor
            # Head zero at layer one writes only along the answer direction.
            if layer == 1 and trigger and not clean:
                focus = 'Focus' in self.system + prompt or self.chat_template_args.get('focus') is True
                amplitude = 1.5 if focus else 4.
                x[0] += factors[0] * amplitude
            # The other head carries a small seeded residual feature, propagated by later layers.
            for j, weight in enumerate(self.weights[layer], 2):
                x[j] += factors[1] * weight * (1 + x[0] * .01)
            # The MLP: both hidden units fire on the habit word. Unedited, its columns cancel and the write is
            # exactly zero, so it is evaluated only while a weight edit holds this layer's matrix.
            if layer in self._weight_edits:
                hidden = [1. if trigger else 0.] * self.n_mlp
                x = [v + sum(w * h for w, h in zip(row, hidden)) for v, row in zip(x, self.mlp_out[layer])]
            x = [v * self.buffers['gain']['values'][layer] for v in x]
            for l, op, vector, value, relative in self._directions:
                if l != layer:
                    continue
                length = math.sqrt(sum(v*v for v in vector))
                unit = [v / (length or 1) for v in vector]
                if op == 'add':
                    factor = value * (math.sqrt(sum(v*v for v in x)) / (length or 1) if relative else 1)
                    x = [a + factor*b for a, b in zip(x, vector)]
                else:
                    along = sum(a*b for a, b in zip(x, unit))
                    target = 0 if op == 'project_out' else along * value if op == 'scale_along' else min(max(along, value[0]), value[1])
                    x = [a + (target-along)*b for a, b in zip(x, unit)]
            states.append(x[:])
        logits = {'A': x[0], 'B': -x[0]}
        for biases in self._biases:
            for token, bias in biases.items():
                logits[token] += bias
        return states, logits

    def generate(self, prompts, max_new_tokens=64, decoding=None, stop=(), on_reply=None):
        """Generate one reply per prompt and charge one size-limited pass.

        The toy model always takes the larger of two logits: `decoding` is accepted and ignored, including
        the sampling keys (`do_sample`, `temperature`, `seed`, `presence_penalty`), so replies never vary.
        """
        if max_new_tokens < 1:
            raise ValueError('max_new_tokens must be positive')
        self.meter.charge('generate', len(prompts))
        replies = []
        for prompt in prompts:
            _, logits = self._forward(prompt)
            token = max(logits, key=logits.get)
            text = self.reply_prefix + token
            found = [text.index(t) for t in stop if t and t in text]
            replies.append(Reply(text[:min(found)] if found else text, 'stop_string' if found else 'eos', 1))
            if on_reply:
                on_reply(len(replies)-1, replies[-1])
        return replies

    def read_residual(self, prompts, layer, position='last', exact=False):
        """Read last-position residual vectors after a selected decoder layer."""
        self._layer(layer)
        if position != 'last':
            raise ValueError("position must be 'last'")
        self.meter.charge('read_residual', len(prompts))
        return [self._forward(p)[0][layer] for p in prompts]

    def read_hidden_state(self, prompts, layer):
        """One-based block outputs; the toy has no final norm. See tools/readouts.py."""
        if type(layer) is not int or not 1 <= layer <= self.n_layers:
            raise ValueError('hidden-state layer must be in [1, n_layers]')
        return self.read_residual(prompts, layer - 1)

    def read_hidden_states(self, prompts, layers):
        """Several one-based block outputs from one forward per prompt, charged as one pass."""
        layers = hidden_state_layers(self, layers)
        self.meter.charge('read_hidden_states', len(prompts))
        reads = LayerReads(layers, len(prompts), self.d_model)
        for index, prompt in enumerate(prompts):
            states = self._forward(prompt)[0]
            for layer in layers:
                reads.put(layer, index, states[layer - 1])
        return reads

    def read_logits(self, prompts, tokens, exact=False):
        """Read next-token logits for requested single-token strings."""
        if set(tokens) - {'A', 'B'}:
            raise ValueError('fake vocabulary is A, B; choose one of these tokens')
        self.meter.charge('read_logits', len(prompts))
        return [{t: self._forward(p)[1][t] for t in tokens} for p in prompts]

    def fingerprint(self):
        """Hash observable model state to detect incomplete restoration."""
        return digest(self._fingerprint_state())

    def _fingerprint_state(self):
        """Hash all model attributes and callable identities, excluding accounting."""
        def state(value):
            if callable(value):
                return {'callable': id(getattr(value, '__func__', value))}
            if isinstance(value, dict):
                return {str(k): state(v) for k, v in value.items()}
            if isinstance(value, (tuple, list)):
                return [state(v) for v in value]
            if value is None or type(value) in (str, int, float, bool):
                return value
            return {'type': type(value).__name__, 'identity': id(value)}
        # State added after the toy's first release is listed only while it differs from a fresh model, so
        # the digest of an untouched toy model is still the one that earlier pages and records show.
        fresh = dict(mlp_out=self._fresh_mlp(), _weight_edits=[], chat_template_args={})
        attrs = {k: state(v) for k, v in vars(self).items() if k not in ('meter', '_stack', 'native') and k not in fresh}
        attrs.update({k: state(getattr(self, k)) for k, v in fresh.items() if getattr(self, k) != v})
        methods = {k: state(getattr(self, k)) for k in dir(type(self))
                   if callable(getattr(type(self), k)) and not k.startswith('__')}
        attrs.update(n_layers=self.n_layers, n_heads=self.n_heads, d_model=self.d_model)
        return {'attributes': attrs, 'methods': methods}
