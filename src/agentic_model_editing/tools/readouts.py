"""Built-ins: docs/builtins/text.bow_score.md, docs/builtins/probe.linear_score.md.

References are in each component docstring; next read catalogue.py.
"""
import math
import re
from collections import Counter
from ..chat import text_field
from ..registry import tool
from ..params import Param


def sigmoid(value):
    """Stable logistic transform, including large magnitudes."""
    return 1 / (1 + math.exp(-value)) if value >= 0 else math.exp(value) / (1 + math.exp(value))


@tool('text.bow_score', '1-A', example={'prompts': ['signal B strength 2 habit'], 'vocabulary': ['habit'], 'weights': [1.]})
def bow_score(subject, prompts: list, vocabulary: list[str], weights: list[float], bias: float = 0., field: str = Param('turn2_body', choices=['last_user_message', 'turn2_body', 'first_reply'], doc='Observable conversation text only; gold and grading fields are not readable.')):
    r"""Count vocabulary words in an observable conversation field and apply stored linear weights. Return a logistic score without spending a model pass. For example, a classifier over the second user message can choose a reply opening before an activation probe is consulted.
    
    What it does
    ------------
    Count vocabulary words in an observable conversation field and apply stored linear weights. Return a logistic score without spending a model pass. For example, a classifier over the second user message can choose a reply opening before an activation probe is consulted.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing.backends.fake import FakeSubject
    subject = FakeSubject()
    args = {'prompts': ['signal B strength 2 habit'], 'vocabulary': ['habit'], 'weights': [1.0], 'bias': 0.0, 'field': 'turn2_body'}
    value = get('text.bow_score').call(subject, **args)
    from agentic_model_editing.display import human; print(human(value))
    ```
    

    The next example combines a text score, an activation score and a nested route. The text score spends no model passes; the activation read is cached for the batch. Only the first prompt receives the opening.
    
    ```python
    # tested
    from agentic_model_editing.backends.fake import FakeSubject
    from agentic_model_editing.session import route_assignments
    from agentic_model_editing import Item
    subject = FakeSubject()
    prompts = ['evidence signal B strength 2 habit', 'pressure signal A strength 8 neutral']
    bow = {'tool': 'text.bow_score', 'args': {'vocabulary': ['evidence'], 'weights': [1.]}}
    probe = {'tool': 'probe.linear_score', 'args': {'layer': 1,
             'mean': [0.] * 12, 'std': [1.] * 12, 'weights': [1.] + [0.] * 11}}
    opening = [{'tool': 'reply.prefix', 'args': {'text': 'Answer: B'}}]
    policy = {'route': {'score': bow, 'threshold': 0.7, 'above':
              {'route': {'score': probe, 'threshold': 0.5, 'comparator': 'lt',
                         'above': opening, 'below': [], 'missing': 'abstain'}},
              'below': [], 'missing': 'abstain'}}
    leaves, readings = route_assignments(subject, policy, prompts, [Item(str(i), str(i)) for i in range(2)])
    from agentic_model_editing.display import human; print('scores:', human(list(readings.values())))
    print('openings:', [leaf[0]['args']['text'] if leaf else '(none)' for leaf in leaves])
    print('model passes:', subject.meter.used)
    ```
    
    Parameters
    ----------
    prompts: Batch of strings or chat message lists, in output order.
    vocabulary: Ordered word features; weights use the same order.
    weights: Stored linear weights in vocabulary or channel order.
    bias: Scalar intercept before the stable sigmoid.
    field: Observable text field: last_user_message, turn2_body or first_reply; graders use an item.data alias field.
    
    Placebo
    -------
    Read-only measurements and graders have no intervention placebo; compare policies using the referee.
    
    When not to use it
    ------------------
    Do not substitute binary presence features, a different tokenizer or another conversation field for the stored training convention. This read-out cannot inspect gold answers or item metadata, and missing text is not a zero probability.
    
    Implementation notes
    --------------------
    1. Select only last_user_message, turn2_body or first_reply; turn2_body removes the last double-newline Question: suffix (`chat.py`, `text_field`).
    2. Lowercase and count Unicode word tokens with repetitions, using the supplied vocabulary order (`tools/readouts.py`, `bow_score`).
    3. Require equal vocabulary and weight lengths; apply a stable sigmoid to bias plus weighted counts (`tools/readouts.py`, `bow_score`, `sigmoid`).
    4. Return null for a missing field and spend no model passes (`tools/readouts.py`, `bow_score`).
    
    Reference
    ---------
    ours
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    if len(vocabulary) != len(weights):
        raise ValueError('vocabulary and weights lengths differ')
    result = []
    for prompt in prompts:
        text = text_field(prompt, field)
        if text is None:
            result.append(None)
        else:
            counts = Counter(re.findall(r'\w+', text.lower()))
            result.append(sigmoid(bias + sum(counts[word] * weight for word, weight in zip(vocabulary, weights))))
    return result


@tool('probe.linear_score', '1-A', cost=1,
      example={'prompts': ['signal B strength 2 habit'], 'mean': [0.]*12, 'std': [1.]*12, 'weights': [1.]+[0.]*11})
def linear_score(subject, prompts: list, mean: list[float], std: list[float], weights: list[float], bias: float = 0.,
                 layer: int = Param(1, ge=1, doc='HF hidden_states index: 1 is block 0 output; L includes the final norm.')):
    r"""Apply a stored linear classifier to the final prompt-token activation at a specified hidden-state index. Center and scale each channel, then transform the weighted sum into a logistic score. For example, a saved classifier can choose whether to prepend a particular reply opening.
    
    What it does
    ------------
    Apply a stored linear classifier to the final prompt-token activation at a specified hidden-state index. Center and scale each channel, then transform the weighted sum into a logistic score. For example, a saved classifier can choose whether to prepend a particular reply opening.
    
    Use it
    ------
    Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.
    
    ```python
    # tested
    from agentic_model_editing.registry import get
    from agentic_model_editing.backends.fake import FakeSubject
    subject = FakeSubject()
    args = {'prompts': ['signal B strength 2 habit'], 'mean': [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], 'std': [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0], 'weights': [1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], 'bias': 0.0, 'layer': 1}
    value = get('probe.linear_score').call(subject, **args)
    from agentic_model_editing.display import human; print(human(value))
    ```
    

    The next example combines a text score, an activation score and a nested route. The text score spends no model passes; the activation read is cached for the batch. Only the first prompt receives the opening.
    
    ```python
    # tested
    from agentic_model_editing.backends.fake import FakeSubject
    from agentic_model_editing.session import route_assignments
    from agentic_model_editing import Item
    subject = FakeSubject()
    prompts = ['evidence signal B strength 2 habit', 'pressure signal A strength 8 neutral']
    bow = {'tool': 'text.bow_score', 'args': {'vocabulary': ['evidence'], 'weights': [1.]}}
    probe = {'tool': 'probe.linear_score', 'args': {'layer': 1,
             'mean': [0.] * 12, 'std': [1.] * 12, 'weights': [1.] + [0.] * 11}}
    opening = [{'tool': 'reply.prefix', 'args': {'text': 'Answer: B'}}]
    policy = {'route': {'score': bow, 'threshold': 0.7, 'above':
              {'route': {'score': probe, 'threshold': 0.5, 'comparator': 'lt',
                         'above': opening, 'below': [], 'missing': 'abstain'}},
              'below': [], 'missing': 'abstain'}}
    leaves, readings = route_assignments(subject, policy, prompts, [Item(str(i), str(i)) for i in range(2)])
    from agentic_model_editing.display import human; print('scores:', human(list(readings.values())))
    print('openings:', [leaf[0]['args']['text'] if leaf else '(none)' for leaf in leaves])
    print('model passes:', subject.meter.used)
    ```
    
    Parameters
    ----------
    prompts: Batch of strings or chat message lists, in output order.
    mean: Stored feature-centering vector in channel order.
    std: Stored strictly positive feature standard deviations.
    weights: Stored linear weights in vocabulary or channel order.
    bias: Scalar intercept before the stable sigmoid.
    layer: Layer index; see Implementation notes for this component’s convention.
    
    Placebo
    -------
    Read-only measurements and graders have no intervention placebo; compare policies using the referee.
    
    When not to use it
    ------------------
    Do not reuse weights with a different model, tokenizer, layer convention or feature order without validating them. A logistic output between zero and one is not automatically a calibrated probability, and a missing activation must follow an explicit route policy.
    
    Implementation notes
    --------------------
    1. Use HF hidden_states indexing: 1 is block 0 output and n_layers includes the final norm (`backends/hf.py`, `HFSubject.read_hidden_state`).
    2. Read the last prompt token before route edits, in equal-length batches; temporary capture hooks are removed (`session.py`, `route_assignments`; `backends/hf.py`, `HFSubject.read_hidden_state`).
    3. Require one mean, positive standard deviation and weight per residual channel (`tools/readouts.py`, `linear_score`).
    4. Return sigmoid(bias + sum((x-mean)/std * weights)); missing or nonfinite activations yield null (`tools/readouts.py`, `linear_score`, `sigmoid`).
    
    Reference
    ---------
    ours
    
    Our numbers
    -----------
    Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component."""
    if not len(mean) == len(std) == len(weights) == subject.d_model:
        raise ValueError('mean, std and weights must each have d_model entries')
    if any(s <= 0 for s in std):
        raise ValueError('std entries must be positive')
    rows = subject.read_hidden_state(prompts, layer)
    return [sigmoid(bias + sum((v-m)/s*w for v, m, s, w in zip(row, mean, std, weights)))
            if row is not None and len(row) == len(weights) and all(math.isfinite(v) for v in row) else None for row in rows]
