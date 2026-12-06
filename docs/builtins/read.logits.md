# read.logits

[tool source](../../src/agentic_model_editing/tools/__init__.py) · function `logits` · version 1-A

## What it does

Read selected next-token scores at the end of each prompt. These raw logits include active token biases and can reveal an edit effect before generating a reply. For example, compare the A and B scores before, during and after an intervention.

## Use it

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

```text
[{"A": 2.040, "B": -2.040}]
```

## Parameters

parameter | type | default | bounds / choices | meaning
--- | --- | --- | --- | ---
prompts | array | required |  | Batch of strings or chat message lists, in output order.
tokens | array | required |  | Strings that each encode to exactly one vocabulary token.

## Placebo

Read-only measurements and graders have no intervention placebo; compare policies using the referee.

## When not to use it

Do not treat a raw logit as a probability or use a multi-token answer as one requested token. Tokenization can differ across models, so verify the selected strings before comparing them.

## Implementation notes

1. Every requested string must encode to exactly one token (`backends/hf.py`, `HFSubject._token`).
2. Take the last prompt position and add active token biases (`backends/hf.py`, `HFSubject.read_logits`, `HFSubject._biased`).
3. A public batch costs one pass even when split into equal-length internal batches (`backends/hf.py`, `HFSubject.read_logits`, `HFSubject._batches`).

## Reference

ours

## Our numbers

Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component.

The doctor measured the backend operations used by this tool. These checks establish operation and restoration on the recorded inputs, not an isolated score gain or a component-level checker result.

model and revision | backend checks
--- | ---
Qwen/Qwen3.5-0.8B @ 2fc06364715b967f1860aea9cf38778875588b17 | read_logits fingerprint: PASS; read_logits cost: PASS; logits padding invariance: PASS
google/gemma-4-E2B-it @ 4adf15748de9e1a0097b6274cee9c15836c41c37 | read_logits fingerprint: PASS; read_logits cost: PASS; logits padding invariance: PASS
unsloth/Llama-3.2-3B-Instruct @ 006f5dcd1393c3add266de40994ba96225e9689d | read_logits fingerprint: PASS; read_logits cost: PASS; logits padding invariance: PASS

No stored-policy replay exercising this component is published.

No built-in search benchmark records are published for this component.
