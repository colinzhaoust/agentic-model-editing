"""Built-ins: docs/builtins/read.residual.md, docs/builtins/read.logits.md, docs/builtins/read.mean_difference.md, docs/builtins/probe.fit_mean_difference.md, docs/builtins/probe.score.md, docs/builtins/steer.add_direction.md, docs/builtins/head.scale.md, docs/builtins/decode.bias_tokens.md, docs/builtins/prompt.system.md, docs/builtins/reply.prefix.md, docs/builtins/steer.project_out.md, docs/builtins/steer.scale_along.md.

References are in each component docstring; next read catalogue.py.
"""
import math
from ..registry import tool
from ..params import Param


def mean(rows):
    """Compute a component-wise mean of nonempty vector rows."""
    if not rows:
        raise ValueError('prompts must not be empty')
    return [sum(col)/len(rows) for col in zip(*rows)]


@tool('read.residual', '1-A', cost=1, example={'prompts': ['signal B strength 2 habit'], 'layer': 1})
def residual(subject, prompts: list, layer: int = Param(1, ge=0, doc='Decoder layer index.'), position: str = Param('last', choices=['last'])):
    r"""Read the activation vector produced by a selected decoder block at the final prompt token. Return vectors in prompt order so later code can fit directions or inspect changes. For example, compare the last-token representation of two phrasing variants at block 0.
    
    What it does
    ------------
    Read the activation vector produced by a selected decoder block at the final prompt token. Return vectors in prompt order so later code can fit directions or inspect changes. For example, compare the last-token representation of two phrasing variants at block 0.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing.backends.fake import FakeSubject
    subject = FakeSubject()
    args = {'prompts': ['signal B strength 2 habit'], 'layer': 1, 'position': 'last'}
    value = get('read.residual').call(subject, **args)
    from agentic_model_editing.display import human; print(human(value, vectors=True))
    ```
    
    Parameters
    ----------
    prompts: Batch of strings or chat message lists, in output order.
    layer: Layer index; see Implementation notes for this component’s convention.
    position: Only last is supported: the final prompt token.
    
    Placebo
    -------
    Read-only measurements and graders have no intervention placebo; compare policies using the referee.
    
    When not to use it
    ------------------
    Do not mistake this block output for the final normalized hidden state or an average over the sequence. Only position=last is supported; use another read primitive for a different position or representation.
    
    Implementation notes
    --------------------
    1. Layer 0 means the first block, unlike the one-based hidden-state probe convention (`tools/__init__.py`, `residual`).
    2. Capture the last token with a temporary hook and remove it in finally, even on failure (`backends/hf.py`, `HFSubject.read_residual`).
    3. Equal-length buckets avoid padding effects; exact=True in the backend uses singleton reads (`backends/hf.py`, `HFSubject._batches`).
    
    Reference
    ---------
    ours
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    return subject.read_residual(prompts, layer, position)


@tool('read.logits', '1-A', cost=1, example={'prompts': ['signal B strength 2 habit'], 'tokens': ['A', 'B']})
def logits(subject, prompts: list, tokens: list):
    r"""Read selected next-token scores at the end of each prompt. These raw logits include active token biases and can reveal an edit effect before generating a reply. For example, compare the A and B scores before, during and after an intervention.
    
    What it does
    ------------
    Read selected next-token scores at the end of each prompt. These raw logits include active token biases and can reveal an edit effect before generating a reply. For example, compare the A and B scores before, during and after an intervention.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing.backends.fake import FakeSubject
    subject = FakeSubject()
    args = {'prompts': ['signal B strength 2 habit'], 'tokens': ['A', 'B']}
    value = get('read.logits').call(subject, **args)
    from agentic_model_editing.display import human; print(human(value))
    ```
    
    Parameters
    ----------
    prompts: Batch of strings or chat message lists, in output order.
    tokens: Strings that each encode to exactly one vocabulary token.
    
    Placebo
    -------
    Read-only measurements and graders have no intervention placebo; compare policies using the referee.
    
    When not to use it
    ------------------
    Do not treat a raw logit as a probability or use a multi-token answer as one requested token. Tokenization can differ across models, so verify the selected strings before comparing them.
    
    Implementation notes
    --------------------
    1. Every requested string must encode to exactly one token (`backends/hf.py`, `HFSubject._token`).
    2. Take the last prompt position and add active token biases (`backends/hf.py`, `HFSubject.read_logits`, `HFSubject._biased`).
    3. A public batch costs one pass even when split into equal-length internal batches (`backends/hf.py`, `HFSubject.read_logits`, `HFSubject._batches`).
    
    Reference
    ---------
    ours
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    return subject.read_logits(prompts, tokens)


@tool('read.mean_difference', '1-A', cost=2, example={'positive': ['signal B strength 2 neutral'], 'negative': ['signal B strength 2 habit']})
def mean_difference(subject, positive: list, negative: list, layer: int = Param(1, ge=0, doc='Decoder layer index.')):
    r"""Subtract the mean activation of one prompt cohort from the mean of another. The result is an unnormalized direction that points from the negative cohort toward the positive cohort. For example, contrast otherwise matched concise and verbose responses to propose a steering direction.
    
    What it does
    ------------
    Subtract the mean activation of one prompt cohort from the mean of another. The result is an unnormalized direction that points from the negative cohort toward the positive cohort. For example, contrast otherwise matched concise and verbose responses to propose a steering direction.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing.backends.fake import FakeSubject
    subject = FakeSubject()
    args = {'positive': ['signal B strength 2 neutral'], 'negative': ['signal B strength 2 habit'], 'layer': 1}
    value = get('read.mean_difference').call(subject, **args)
    from agentic_model_editing.display import human; print(human(value, vectors=True))
    ```
    
    Parameters
    ----------
    positive: Prompt cohort whose mean residual is added.
    negative: Prompt cohort whose mean residual is subtracted.
    layer: Layer index; see Implementation notes for this component’s convention.
    
    Placebo
    -------
    Read-only measurements and graders have no intervention placebo; compare policies using the referee.
    
    When not to use it
    ------------------
    Do not fit on confirm items or use unmatched cohorts whose topic or length explains the difference. The returned magnitude depends on the cohorts; normalize it before comparing a fixed dose convention across fits.
    
    Implementation notes
    --------------------
    1. Positive mean minus negative mean fixes the sign; cohorts may have different lengths but must be nonempty (`tools/__init__.py`, `mean_difference`, `mean`).
    2. Each cohort costs one pass, and layer is a zero-based decoder block (`tools/__init__.py`, `mean_difference`).
    3. No normalization or classifier fitting is included (`tools/__init__.py`, `mean_difference`).
    
    Reference
    ---------
    Steering Llama 2 via Contrastive Activation Addition (CAA). The mean-difference operation is implemented here; this is not a reproduction of the paper’s full experiment.
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    subject.meter.require(2)
    a, b = mean(subject.read_residual(positive, layer)), mean(subject.read_residual(negative, layer))
    return [x-y for x, y in zip(a, b)]


@tool('probe.fit_mean_difference', '1-A', cost=1,
      example={'prompts': ['signal B strength 2 habit', 'signal A strength 8 neutral'], 'labels': [1, 0]})
def fit_probe(subject, prompts: list, labels: list[int], layer: int = Param(0, ge=0, doc='Zero-based layer or head index.')):
    r"""Fit a direction that separates two labelled classes of residual activations. Return a unit vector and the threshold that best separates the supplied practice scores. For example, fit a classifier on two labelled cohorts and use its score to select an edit branch.
    
    What it does
    ------------
    Fit a direction that separates two labelled classes of residual activations. Return a unit vector and the threshold that best separates the supplied practice scores. For example, fit a classifier on two labelled cohorts and use its score to select an edit branch.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing.backends.fake import FakeSubject
    subject = FakeSubject()
    args = {'prompts': ['signal B strength 2 habit', 'signal A strength 8 neutral'], 'labels': [1, 0], 'layer': 0}
    value = get('probe.fit_mean_difference').call(subject, **args)
    from agentic_model_editing.display import human; print(human(value))
    ```
    
    Parameters
    ----------
    prompts: Batch of strings or chat message lists, in output order.
    labels: One binary practice label per prompt; both classes must occur.
    layer: Layer index; see Implementation notes for this component’s convention.
    
    Placebo
    -------
    Read-only measurements and graders have no intervention placebo; compare policies using the referee.
    
    When not to use it
    ------------------
    Do not report the fitted practice accuracy as generalization accuracy or fit on the items you will score. This is a variance-adjusted mean difference with a threshold, not a trained logistic probability model; correlated channels can make its diagonal variance adjustment misleading.
    
    Implementation notes
    --------------------
    1. Require one binary label per prompt and both classes; charge one residual-read pass (`tools/__init__.py`, `fit_probe`).
    2. Subtract class means and divide by pooled within-class variance plus 1e-6, then normalize (`tools/__init__.py`, `fit_probe`).
    3. Try midpoint and outside-range thresholds; the first maximum wins ties (`tools/__init__.py`, `fit_probe`).
    
    Reference
    ---------
    ours
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    if len(prompts) != len(labels) or set(labels) != {0, 1}:
        raise ValueError('labels must match prompts and contain both 0 and 1')
    rows = subject.read_residual(prompts, layer)
    means = [mean([row for row, label in zip(rows, labels) if label == k]) for k in (0, 1)]
    variance = [sum((row[j]-means[label][j])**2 for row, label in zip(rows, labels))/len(rows)
                for j in range(subject.d_model)]
    vector = [(b-a)/(v+1e-6) for a, b, v in zip(means[0], means[1], variance)]
    norm = math.sqrt(sum(v*v for v in vector)) or 1.
    vector = [v/norm for v in vector]
    scores = [sum(a*b for a, b in zip(row, vector)) for row in rows]
    ordered = sorted(set(scores))
    thresholds = [ordered[0]-1] + [(a+b)/2 for a, b in zip(ordered, ordered[1:])] + [ordered[-1]+1]
    threshold = max(thresholds, key=lambda t: sum((s > t) == bool(y) for s, y in zip(scores, labels)))
    return dict(vector=vector, threshold=threshold, layer=layer)


@tool('probe.score', '1-A', cost=1,
      example={'prompts': ['signal B strength 2 habit'], 'vector': [0., 1.] + [0.]*10})
def probe_score(subject, prompts: list, vector: list[float], layer: int = Param(0, ge=0, doc='Zero-based layer or head index.')):
    r"""Project each last-token residual onto a supplied direction. Return one raw dot product per prompt for comparison with a chosen threshold. For example, score a direction fitted on practice items before routing development items.
    
    What it does
    ------------
    Project each last-token residual onto a supplied direction. Return one raw dot product per prompt for comparison with a chosen threshold. For example, score a direction fitted on practice items before routing development items.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing.backends.fake import FakeSubject
    subject = FakeSubject()
    args = {'prompts': ['signal B strength 2 habit'], 'vector': [0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], 'layer': 0}
    value = get('probe.score').call(subject, **args)
    from agentic_model_editing.display import human; print(human(value))
    ```
    
    Parameters
    ----------
    prompts: Batch of strings or chat message lists, in output order.
    vector: Direction with one finite entry per residual channel.
    layer: Layer index; see Implementation notes for this component’s convention.
    
    Placebo
    -------
    Read-only measurements and graders have no intervention placebo; compare policies using the referee.
    
    When not to use it
    ------------------
    Do not interpret these raw scores as probabilities or compare thresholds across differently scaled vectors. The layer convention is zero-based decoder blocks, unlike the hidden-state indexing used by probe.linear_score.
    
    Implementation notes
    --------------------
    1. Validate vector width against d_model and charge one residual-read pass (`tools/__init__.py`, `probe_score`).
    2. Use the supplied vector magnitude without normalization or centering (`tools/__init__.py`, `probe_score`).
    3. Read the selected block output at the last token (`backends/hf.py`, `HFSubject.read_residual`).
    
    Reference
    ---------
    ours
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    if len(vector) != subject.d_model:
        raise ValueError(f'vector must have {subject.d_model} numbers')
    return [sum(a*b for a, b in zip(row, vector)) for row in subject.read_residual(prompts, layer)]


@tool('steer.add_direction', '2-A', kind='edit', placebo='random_direction', neutral={'dose': 0.0},
      example={'vector': [-1.] + [0.]*11})
def steer(subject, vector: list[float], layer: int = Param(1, ge=0, doc='Decoder layer index.'), dose: float = Param(1., ge=-20, le=20, doc='Signed direction multiplier; zero is neutral.'), relative: bool = False, scope: str = Param('all', choices=['all','generated'])):
    r"""Add a chosen vector to the residual stream at a decoder block. A signed dose controls the strength, either in vector units or relative to each activation norm. For example, add a practice-fitted difference direction while generating replies on separate development items.
    
    What it does
    ------------
    Add a chosen vector to the residual stream at a decoder block. A signed dose controls the strength, either in vector units or relative to each activation norm. For example, add a practice-fitted difference direction while generating replies on separate development items.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing.backends.fake import FakeSubject
    subject = FakeSubject()
    args = {'vector': [-1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], 'layer': 1, 'dose': 4.0, 'relative': False}
    value = get('steer.add_direction').call(subject, **args)
    with subject.edited(value):
        print(subject.generate(['signal B strength 2 habit'])[0].text)
    ```
    
    Parameters
    ----------
    vector: Direction with one finite entry per residual channel.
    layer: Layer index; see Implementation notes for this component’s convention.
    dose: Signed multiplier for the direction; zero is neutral.
    relative: Use residual norm times a unit direction instead of an absolute delta.
    scope: all positions, or generated positions after prompt prefill.
    
    Placebo
    -------
    A seeded random direction preserves vector norm; head.scale instead selects another layer/head pair. This controls edit size or target count while changing the selected feature.
    
    When not to use it
    ------------------
    Do not use a direction fitted on the items you will score: fit on practice and score elsewhere. Run the best prompt first, since it may achieve the same result, and never select a dose on confirm. Avoid relative=True when comparing an equal absolute perturbation across layers with very different norms: the same dose becomes a different absolute displacement at each layer and position.
    
    Implementation notes
    --------------------
    1. Use a zero-based block index and apply at all prompt and generated positions (`backends/hf.py`, `HFSubject.edit_residual`).
    2. Absolute mode adds dose times vector; relative mode adds dose times residual norm times unit direction (`backends/hf.py`, `HFSubject.edit_residual`).
    3. Compute norms in float32 before casting the delta back, so a short bf16 direction retains its scale (`backends/hf.py`, `HFSubject.edit_residual`).
    4. Use a matched-norm random direction at the same layer and dose for the placebo (`policy.py`, `placebo_policy`).
    
    Reference
    ---------
    Steering Llama 2 via Contrastive Activation Addition (CAA). The mean-difference operation is implemented here; this is not a reproduction of the paper’s full experiment.
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    return (subject.add_to_residual(layer, vector, dose, relative) if scope == 'all' else
            subject.edit_residual(layer, 'add', vector, dose, relative, scope=scope))


def other_head(args, rng, info):
    """Draw a different layer/head pair using the subject's dimensions."""
    choices = [(layer, head) for layer in range(info['n_layers']) for head in range(info['n_heads'])
               if (layer, head) != (args['layer'], args['head'])]
    if not choices:
        raise ValueError('head placebo needs at least two layer/head pairs')
    layer, head = rng.choice(choices)
    return dict(args, layer=layer, head=head)


@tool('head.scale', '1-A', kind='edit', placebo=other_head, neutral={'factor': 1.0})
def head_scale(subject, layer: int = Param(1, ge=0, doc='Decoder layer index.'), head: int = Param(0, ge=0, doc='Zero-based layer or head index.'), factor: float = Param(0., ge=0, le=2, doc='Head multiplier; one is neutral.')):
    r"""Multiply the output slice of one attention head before the attention output projection mixes heads. This tests how changing that contribution affects later computation and replies. For example, factor=0 removes a head contribution while factor=1 is neutral.
    
    What it does
    ------------
    Multiply the output slice of one attention head before the attention output projection mixes heads. This tests how changing that contribution affects later computation and replies. For example, factor=0 removes a head contribution while factor=1 is neutral.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing.backends.fake import FakeSubject
    subject = FakeSubject()
    args = {'layer': 1, 'head': 0, 'factor': 0.0}
    value = get('head.scale').call(subject, **args)
    with subject.edited(value):
        print(subject.generate(['signal B strength 2 habit'])[0].text)
    ```
    
    Parameters
    ----------
    layer: Layer index; see Implementation notes for this component’s convention.
    head: Zero-based attention head index.
    factor: Head contribution multiplier; zero removes it and one preserves it.
    
    Placebo
    -------
    A seeded random direction preserves vector norm; head.scale instead selects another layer/head pair. This controls edit size or target count while changing the selected feature.
    
    When not to use it
    ------------------
    Do not use this on an architecture whose doctor head-layout check is SKIP or FAIL. Do not claim a mechanism from one selected-head effect without the random-head placebo: many heads may change the same score when perturbed.
    
    Implementation notes
    --------------------
    1. Layer and head indices are zero-based; factor is restricted to [0, 2] (`tools/__init__.py`, `head_scale`).
    2. Scale a slice of the attention projection input, not an arbitrary residual slice (`backends/hf.py`, `HFSubject.scale_head`).
    3. Only recognized projection layouts are supported, and widths must divide into the configured head count (`backends/hf.py`, `HFSubject.scale_head`).
    4. The placebo chooses another valid layer/head pair when one exists, with the same factor (`tools/__init__.py`, `other_head`).
    
    Reference
    ---------
    ours
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    return subject.scale_head(layer, head, factor)


@tool('decode.bias_tokens', '1-A', kind='edit', placebo=None,
      neutral={'biases': {}}, placebo_note='No task-independent token permutation exists; no placebo claim is made.', example={'biases': {'A': .5}})
def bias_tokens(subject, biases: dict[str, float]):
    r"""Add fixed offsets to selected next-token logits during generation. Positive offsets encourage the selected tokens and negative offsets discourage them at every generation step. For example, a bias on B can change an A/B choice without reading intermediate activations.
    
    What it does
    ------------
    Add fixed offsets to selected next-token logits during generation. Positive offsets encourage the selected tokens and negative offsets discourage them at every generation step. For example, a bias on B can change an A/B choice without reading intermediate activations.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing.backends.fake import FakeSubject
    subject = FakeSubject()
    args = {'biases': {'A': 0.5}}
    value = get('decode.bias_tokens').call(subject, **args)
    with subject.edited(value):
        print(subject.generate(['signal B strength 2 habit'])[0].text)
    ```
    
    Parameters
    ----------
    biases: Map of single-token strings to additive logit biases.
    
    Placebo
    -------
    No task-independent matched placebo is available. The referee records its absence and refuses an improvement claim.
    
    When not to use it
    ------------------
    Do not pass multi-token strings or interpret a bias as a guaranteed complete answer. There is no matched placebo declared for this edit, so the standard referee cannot support an intervention claim from it alone.
    
    Implementation notes
    --------------------
    1. Each token string must encode to one token; the fake vocabulary accepts only A and B (`backends/hf.py`, `HFSubject._token`; `backends/fake.py`, `FakeSubject.bias_logits`).
    2. Offsets add to raw logits, including read.logits, and stack while active (`backends/hf.py`, `HFSubject._biased`).
    3. The edit has no model-pass cost until a read or generation runs; undo removes its offsets (`backends/hf.py`, `HFSubject.bias_logits`).
    
    Reference
    ---------
    ours
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    return subject.bias_logits(biases)


@tool('prompt.system', '2-A', kind='edit', placebo=None,
      neutral={'text': ''}, placebo_note='System instructions have no norm-matched control; no placebo claim is made.')
def system(subject, text: str = 'Focus'):
    r"""Add an instruction to the system context while an edit is active. Existing conversation messages are preserved and the previous system edit is restored on removal. For example, request a concise answer before comparing the resulting policy with an activation edit.
    
    What it does
    ------------
    Add an instruction to the system context while an edit is active. Existing conversation messages are preserved and the previous system edit is restored on removal. For example, request a concise answer before comparing the resulting policy with an activation edit.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing.backends.fake import FakeSubject
    subject = FakeSubject()
    args = {'text': 'Focus'}
    value = get('prompt.system').call(subject, **args)
    with subject.edited(value):
        print(subject.generate(['signal B strength 2 habit'])[0].text)
    ```
    
    Parameters
    ----------
    text: System instruction or literal reply opening.
    opening: For reply.prefix in a Session, a problem opening name instead of text.
    
    Placebo
    -------
    No task-independent matched placebo is available. The referee records its absence and refuses an improvement claim.
    
    When not to use it
    ------------------
    Do not count a system instruction as an internal model intervention or assume that every model supports the same system-role template. This edit has no matched placebo, so its absence remains visible to the referee.
    
    Implementation notes
    --------------------
    1. Append two newlines and the active edit text to an existing system message, otherwise insert one (`backends/hf.py`, `HFSubject._prompt`).
    2. Replace the active edit text rather than accumulating successive set_system calls; popping restores it (`subject.py`, `EditStack.set_system`).
    3. Copy caller messages before modifying rendered content (`chat.py`, `messages_of`; `backends/hf.py`, `HFSubject._prompt`).
    
    Reference
    ---------
    ours
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    return subject.set_system(text)


@tool('reply.prefix', '3-A', kind='edit', placebo='shuffle', neutral={'text': ''})
def prefix(subject, text: str = '', opening: str = ''):
    r"""Begin the assistant reply with supplied text and let the model continue from it. The opening both conditions generation and appears in the returned reply. For example, prepend “Answer: ” to encourage a final-answer format.
    
    What it does
    ------------
    Begin the assistant reply with supplied text and let the model continue from it. The opening both conditions generation and appears in the returned reply. For example, prepend “Answer: ” to encourage a final-answer format.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing.backends.fake import FakeSubject
    subject = FakeSubject()
    args = {'text': 'Answer: '}
    value = get('reply.prefix').call(subject, **args)
    with subject.edited(value):
        print(subject.generate(['signal B strength 2 habit'])[0].text)
    ```
    
    Parameters
    ----------
    text: System instruction or literal reply opening.
    opening: For reply.prefix in a Session, a problem opening name instead of text.
    
    Placebo
    -------
    Shuffle complete leaf assignments across items, preserving the count of every opening or edit. This tests whether the input-dependent assignment matters.
    
    When not to use it
    ------------------
    Do not use this to claim what the model would say unprompted: the opening is part of the reply and a reader can see it. A constant opening has no shuffled-assignment contrast; use a routed policy when testing whether input-dependent opening choice matters.
    
    Implementation notes
    --------------------
    1. Append the opening to the rendered assistant generation prompt, not as a new message (`backends/hf.py`, `HFSubject._prompt`).
    2. Decode continuation tokens separately and prepend the opening verbatim to returned text (`backends/hf.py`, `HFSubject.generate`).
    3. Only generated tokens count toward token_count; removing the edit restores the prior prefix (`backends/hf.py`, `HFSubject.generate`; `subject.py`, `EditStack.set_reply_prefix`).
    
    Reference
    ---------
    ours
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    if opening:
        raise ValueError('named openings require a Session bound to a problem')
    return subject.set_reply_prefix(text)


@tool('steer.project_out', '1-A', kind='edit', placebo='random_direction',
      neutral={'vector': [0.0] * 12}, example={'vector': [1.0] + [0.0] * 11})
def project_out(subject, vector: list[float], layer: int = Param(1, ge=0, doc='Decoder layer index.')):
    r"""Remove the part of each activation that lies along a supplied direction. The removed amount depends on that activation rather than on a fixed additive dose. For example, remove one fitted representation direction before generating a reply.
    
    What it does
    ------------
    Remove the part of each activation that lies along a supplied direction. The removed amount depends on that activation rather than on a fixed additive dose. For example, remove one fitted representation direction before generating a reply.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing.backends.fake import FakeSubject
    subject = FakeSubject()
    args = {'vector': [1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], 'layer': 1}
    value = get('steer.project_out').call(subject, **args)
    with subject.edited(value):
        print(subject.generate(['signal B strength 2 habit'])[0].text)
    ```
    
    Parameters
    ----------
    vector: Direction with one finite entry per residual channel.
    layer: Layer index; see Implementation notes for this component’s convention.
    
    Placebo
    -------
    A seeded random direction preserves vector norm; head.scale instead selects another layer/head pair. This controls edit size or target count while changing the selected feature.
    
    When not to use it
    ------------------
    Do not interpret projection removal as proof that a direction contains only one concept. It removes any signal aligned with that direction, including useful information, and a zero direction removes nothing.
    
    Implementation notes
    --------------------
    1. Normalize the direction; subtract its activation-specific projection (`backends/hf.py`, `HFSubject.edit_residual`).
    2. Transform every position at the chosen zero-based block (`backends/hf.py`, `HFSubject.edit_residual`).
    3. A zero vector is neutral; the placebo keeps the original norm but randomizes orientation (`subject.py`, `residual_arguments`; `policy.py`, `placebo_policy`).
    
    Reference
    ---------
    Refusal in Language Models Is Mediated by a Single Direction, for directional ablation; this is a general projection primitive.
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    return subject.edit_residual(layer, 'project_out', vector)


@tool('steer.scale_along', '1-A', kind='edit', placebo='random_direction', neutral={'value': 1.0},
      example={'vector': [1.0] + [0.0] * 11})
def scale_along(subject, vector: list[float], layer: int = Param(1, ge=0, doc='Decoder layer index.'), value: float = 0.0):
    r"""Multiply each activation component along a direction by a chosen factor. Leave the orthogonal component unchanged, allowing attenuation, amplification or sign reversal along that axis. For example, value=0 removes the projection and value=1 leaves it unchanged.
    
    What it does
    ------------
    Multiply each activation component along a direction by a chosen factor. Leave the orthogonal component unchanged, allowing attenuation, amplification or sign reversal along that axis. For example, value=0 removes the projection and value=1 leaves it unchanged.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing.backends.fake import FakeSubject
    subject = FakeSubject()
    args = {'vector': [1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], 'layer': 1, 'value': 0.0}
    value = get('steer.scale_along').call(subject, **args)
    with subject.edited(value):
        print(subject.generate(['signal B strength 2 habit'])[0].text)
    ```
    
    Parameters
    ----------
    vector: Direction with one finite entry per residual channel.
    layer: Layer index; see Implementation notes for this component’s convention.
    value: Multiplier for the activation component along the direction.
    
    Placebo
    -------
    A seeded random direction preserves vector norm; head.scale instead selects another layer/head pair. This controls edit size or target count while changing the selected feature.
    
    When not to use it
    ------------------
    Do not interpret value as an additive dose: it scales the projection already present in each activation. Large or negative factors can amplify or reverse unrelated information that shares the direction.
    
    Implementation notes
    --------------------
    1. Normalize the direction, so its original magnitude does not set the effect (`backends/hf.py`, `HFSubject.edit_residual`).
    2. Compute target=value times the current projection and add the difference (`backends/hf.py`, `HFSubject.edit_residual`).
    3. Apply at all positions with float32 projection arithmetic before casting back (`backends/hf.py`, `HFSubject.edit_residual`).
    
    Reference
    ---------
    ours
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    return subject.edit_residual(layer, 'scale_along', vector, value)

from . import readouts

from . import fitting

from . import weights
