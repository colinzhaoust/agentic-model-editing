"""Shared edit stack and accounting, without numerical dependencies.

Next read reference.py for the public interface.
"""
import copy
import hashlib
import json
import math
from array import array
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Protocol, List

PASS_DEFINITION = 'Each generate, read_residual or read_logits call is one pass, up to max_items_per_pass items (default 4096).'


class BudgetExceeded(RuntimeError):
    """A call exceeded the available passes or the maximum items per pass."""
    pass


@dataclass
class PassMeter:
    """Count public model calls and retain their purposes and batch sizes."""
    budget: int = None
    max_items_per_pass: int = 4096
    used: int = 0
    receipts: list = field(default_factory=list)

    def __post_init__(self):
        if type(self.max_items_per_pass) is not int or self.max_items_per_pass < 1:
            raise ValueError('max_items_per_pass must be a positive integer')
        if self.budget is not None and (type(self.budget) is not int or self.budget < 0):
            raise ValueError('budget must be a nonnegative integer')

    @property
    def remaining(self):
        """Return unspent passes, or None for an unlimited budget."""
        return None if self.budget is None else self.budget - self.used

    def require(self, cost):
        """Refuse before execution if the requested cost exceeds the budget."""
        if self.budget is not None and self.used + cost > self.budget:
            raise BudgetExceeded(f'need {cost} passes; only {self.remaining} remain; use fewer candidates or increase budget')

    def charge(self, purpose, batch_size):
        """Record one model call after budget and batch-size preflight."""
        if batch_size > self.max_items_per_pass:
            raise BudgetExceeded(f'pass size {batch_size} exceeds limit {self.max_items_per_pass}. {PASS_DEFINITION}')
        self.require(1)
        self.used += 1
        self.receipts.append(dict(pass_number=self.used, purpose=purpose, batch_size=batch_size))


@dataclass
class Reply:
    """Generated text, finish reason and number of generated tokens."""
    text: str
    finish_reason: str = 'eos'
    token_count: int = 1


class LayerReads:
    """Last-token vectors of several hidden-state layers from one pass, one flat typed array per layer."""
    def __init__(self, layers, count, width, typecode='d'):
        self.layers, self.count, self.width, self.typecode = tuple(layers), count, width, typecode
        size = count * width * array(typecode).itemsize
        self._flat = {layer: array(typecode, bytes(size)) for layer in self.layers}

    def __len__(self):
        return self.count

    def put(self, layer, index, vector):
        """Store one prompt's vector for one layer; typecode 'f' keeps float32 values exactly."""
        if len(vector) != self.width:
            raise ValueError(f'vector must have {self.width} numbers')
        self._flat[layer][index*self.width:(index+1)*self.width] = array(self.typecode, vector)

    def flat(self, layer):
        """Return the layer's vectors row after row in one array of count * width numbers, not copied."""
        return self._flat[layer]

    def rows(self, layer):
        """Return the layer's vectors as lists of floats in prompt order, as read_hidden_state returns them."""
        flat, width = self._flat[layer], self.width
        return [flat[i*width:(i+1)*width].tolist() for i in range(self.count)]


def hidden_state_layers(subject, layers):
    """Validate a nonempty list of distinct one-based hidden-state layers before any pass is charged."""
    layers = list(layers) if isinstance(layers, (list, tuple)) else None
    if not layers or len(set(layers)) != len(layers) or any(type(l) is not int or not 1 <= l <= subject.n_layers for l in layers):
        raise ValueError('hidden-state layers must be distinct integers in [1, n_layers]')
    return layers


@dataclass(frozen=True)
class Ref:
    """A JSON-compatible reference to a named session scratch value."""
    name: str

    def to_json(self):
        """Encode a scratch reference as a plain JSON object."""
        return {'$ref': self.name}


@dataclass
class Edit:
    """A description and an apply callback returning an undo callback. Creation does not apply it."""
    description: dict
    apply: object


class Subject(Protocol):
    """The portable model, read, generation and reversible-edit protocol."""
    name: str
    backend: str
    n_layers: int
    d_model: int
    n_heads: int
    meter: PassMeter
    native: object

    def generate(self, prompts, max_new_tokens=64, decoding=None, stop=(), on_reply=None) -> List[Reply]:
        """Generate one reply per prompt and charge one size-limited pass."""
        ...
    def read_residual(self, prompts, layer, position='last') -> List[List[float]]:
        """Read last-position residual vectors after a selected decoder layer."""
        ...
    def read_hidden_state(self, prompts, layer) -> List[List[float]]:
        """Read one-based HF hidden states; L includes final normalization."""
        ...
    def read_hidden_states(self, prompts, layers) -> 'LayerReads':
        """Read several one-based HF hidden states in one pass; each layer equals its single read."""
        ...
    def read_logits(self, prompts, tokens) -> List[dict]:
        """Read next-token logits for requested single-token strings."""
        ...
    def edit_residual(self, layer, op, vector, value=None, relative=False) -> Edit:
        """Apply add, project_out, scale_along or clamp_along after a layer."""
        ...
    def add_to_residual(self, layer, vector, scale, relative=False) -> Edit:
        """Create an unapplied additive residual edit."""
        ...
    def scale_head(self, layer, head, factor) -> Edit:
        """Create an edit that multiplies one attention head by factor."""
        ...
    def bias_logits(self, biases) -> Edit:
        """Create an edit adding fixed next-token biases."""
        ...
    def set_system(self, text) -> Edit:
        """Create an edit replacing the system instruction until popped."""
        ...
    def set_reply_prefix(self, text) -> Edit:
        """Create an edit replacing the reply prefix until popped."""
        ...
    def set_chat_template(self, args) -> Edit:
        """Create an edit merging chat-template arguments over the current ones until popped."""
        ...
    def edit_weights(self, layer, vector, strength, columns=None) -> Edit:
        """Create an edit removing a direction from columns of a layer's MLP output matrix until popped."""
        ...
    def push(self, edit):
        """Apply an edit and retain its undo callback on the stack."""
        ...
    def pop(self):
        """Remove the last edit and invoke its undo callback."""
        ...
    def clear(self):
        """Undo every edit, collecting failures while continuing cleanup."""
        ...
    def edited(self, *edits):
        """Apply edits within a context and unwind to the original stack depth."""
        ...
    def stack(self) -> list:
        """Return copied descriptions of the currently applied edits."""
        ...
    def fingerprint(self) -> str:
        """Hash observable model state to detect incomplete restoration."""
        ...


def digest(value):
    """Hash a canonical finite JSON value with SHA-256."""
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


class EditStack:
    """Apply reversible edits and unwind all callbacks in reverse order."""
    def _init_stack(self, meter=None):
        self.meter = meter if meter is not None else PassMeter()
        self._stack = []
        self.system = ''
        self.reply_prefix = ''

    def push(self, edit):
        """Apply an edit and retain its undo callback on the stack."""
        if not isinstance(edit, Edit):
            raise ValueError('edit tool must return Edit or a list of Edit objects')
        json.dumps(edit.description, allow_nan=False)
        undo = edit.apply()
        if not callable(undo):
            raise ValueError('Edit.apply must return an undo function')
        self._stack.append((edit, undo))
        return edit

    def pop(self):
        """Remove the last edit and invoke its undo callback."""
        if not self._stack:
            raise ValueError('edit stack is empty')
        edit, undo = self._stack.pop()
        undo()
        return edit

    def _unwind(self, depth, original=None):
        failures = []
        while len(self._stack) > depth:
            try:
                self.pop()
            except Exception as exc:
                failures.append(exc)
        if failures:
            raise RuntimeError('undo failures: ' + '; '.join(str(e) for e in failures)) from (original or failures[0])

    def clear(self):
        """Undo every edit, collecting failures while continuing cleanup."""
        self._unwind(0)

    @contextmanager
    def edited(self, *edits):
        """Apply edits within a context and unwind to the original stack depth."""
        depth = len(self._stack)
        original = None
        try:
            for edit in edits:
                self.push(edit)
            yield self
        except BaseException as exc:
            original = exc
            raise
        finally:
            self._unwind(depth, original)

    def stack(self):
        """Return copied descriptions of the currently applied edits."""
        return [copy.deepcopy(e.description) for e, _ in self._stack]

    def _setting(self, attr, value):
        def apply():
            previous = getattr(self, attr)
            setattr(self, attr, value)
            return lambda: setattr(self, attr, previous)
        return Edit({'op': attr, 'text': value}, apply)

    def set_system(self, text):
        """Create an edit replacing the system instruction until popped."""
        return self._setting('system', text)

    def set_reply_prefix(self, text):
        """Create an edit replacing the reply prefix until popped."""
        return self._setting('reply_prefix', text)

    def set_chat_template(self, args):
        """Create an edit merging chat-template arguments over the current ones until popped."""
        args = template_arguments(args, 'chat_template')
        def apply():
            previous = getattr(self, 'chat_template_args', {})
            self.chat_template_args = dict(previous, **args)
            return lambda: setattr(self, 'chat_template_args', previous)
        return Edit({'op': 'chat_template', 'args': copy.deepcopy(args)}, apply)

    def _layer(self, layer):
        if type(layer) is not int or not 0 <= layer < self.n_layers:
            raise ValueError(f'layer must be in [0, {self.n_layers - 1}]')


class MeterView:
    """Read-only accounting available to tools; forwards charge the underlying meter."""
    def __init__(self, meter):
        object.__setattr__(self, '_meter', meter)

    def __setattr__(self, name, value):
        raise AttributeError('tool meter is read-only')

    @property
    def budget(self):
        """Return the configured pass budget without allowing mutation."""
        return self._meter.budget

    @property
    def used(self):
        """Return the number of charged public calls."""
        return self._meter.used

    @property
    def remaining(self):
        """Return unspent passes, or None for an unlimited budget."""
        return self._meter.remaining

    @property
    def receipts(self):
        """Return a copy of purpose and batch-size accounting entries."""
        return copy.deepcopy(self._meter.receipts)

    def require(self, cost):
        """Refuse before execution if the requested cost exceeds the budget."""
        self._meter.require(cost)


class ToolSubject:
    """Delegate primitives while exposing accounting as a read-only view."""
    def __init__(self, subject, practice=None, seed=0):
        object.__setattr__(self, '_subject', subject)
        object.__setattr__(self, '_practice', copy.deepcopy(practice))
        object.__setattr__(self, 'seed', seed)

    def practice_items(self):
        """Return only the public practice rows explicitly bound by a session."""
        if self._practice is None:
            raise ValueError('this fit tool requires a session with public practice items')
        return copy.deepcopy(self._practice)


    @property
    def meter(self):
        """Expose read-only pass accounting to tool implementations."""
        return MeterView(self._subject.meter)

    def __getattr__(self, name):
        return getattr(self._subject, name)

    def __setattr__(self, name, value):
        if name == 'meter':
            raise AttributeError('tool meter is read-only')
        setattr(self._subject, name, value)


def residual_arguments(subject, layer, op, vector, value):
    """Validate a residual operation before any hook is installed."""
    subject._layer(layer)
    if len(vector) != subject.d_model or not all(type(x) in (int, float) and math.isfinite(x) for x in vector):
        raise ValueError(f'vector must have {subject.d_model} finite numbers')
    if op not in ('add', 'project_out', 'scale_along', 'clamp_along'):
        raise ValueError('op must be add, project_out, scale_along or clamp_along')
    if op in ('add', 'scale_along') and (type(value) not in (int, float) or not math.isfinite(value)):
        raise ValueError(f'{op} needs a finite value')
    if op == 'clamp_along' and (not isinstance(value, (list, tuple)) or len(value) != 2 or
            any(type(v) not in (int, float) or not math.isfinite(v) for v in value) or value[0] > value[1]):
        raise ValueError('clamp_along needs value=[lo, hi] with lo <= hi')


def weight_arguments(subject, layer, vector, strength, columns, width):
    """Validate a weight edit before anything is written; return its sorted unique columns, or None for all."""
    subject._layer(layer)
    if (not isinstance(vector, (list, tuple)) or len(vector) != subject.d_model
            or not all(type(x) in (int, float) and math.isfinite(x) for x in vector)):
        raise ValueError(f'vector must have {subject.d_model} finite numbers')
    if not any(vector):
        raise ValueError('vector must not be all zeros: a weight edit needs a direction; strength 0 is the no-op')
    if type(strength) not in (int, float) or not math.isfinite(strength):
        raise ValueError('strength must be a finite number')
    if columns is None:
        return None
    if not isinstance(columns, (list, tuple)) or not columns:
        raise ValueError('columns must be a nonempty list of column indices; leave it out to edit every column')
    if any(type(c) is not int for c in columns):
        raise ValueError('columns must be integers')
    if any(not 0 <= c < width for c in columns):
        raise ValueError(f'columns must be in [0, {width - 1}]: the MLP output matrix of layer {layer} has {width} columns')
    return sorted(set(columns))


def template_arguments(value, label):
    """Require a JSON object with text keys, as chat-template arguments and decoding overrides are; return a copy."""
    if not isinstance(value, dict) or any(not isinstance(key, str) or not key for key in value):
        raise ValueError(f'{label} must be an object with text keys, for example {{"enable_thinking": false}}')
    try:
        json.dumps(value, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError(f'{label} must contain only finite JSON values') from exc
    return copy.deepcopy(value)


def _changed_state(before, after, prefix=''):
    if before == after:
        return []
    if isinstance(before, dict) and isinstance(after, dict):
        changed = []
        for key in sorted(set(before) | set(after)):
            path = prefix + '.' + key if prefix else key
            if key not in before or key not in after:
                changed.append(path)
            else:
                changed.extend(_changed_state(before[key], after[key], path))
        return changed
    return [prefix or 'subject fingerprint']


def _baseline_message(subject, state):
    if state is None or not hasattr(subject, '_fingerprint_state'):
        return 'subject fingerprint'
    return ', '.join(_changed_state(state, subject._fingerprint_state())) or 'subject fingerprint'
