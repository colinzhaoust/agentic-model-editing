# read.residual

[tool source](../../src/agentic_model_editing/tools/__init__.py) · function `residual` · version 1-A

## What it does

Read the activation vector produced by a selected decoder block at the final prompt token. Return vectors in prompt order so later code can fit directions or inspect changes. For example, compare the last-token representation of two phrasing variants at block 0.

## Use it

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

```text
[[2, 0.25, 0.01508, 0.005152, …]]
```

## Parameters

parameter | type | default | bounds / choices | meaning
--- | --- | --- | --- | ---
prompts | array | required |  | Batch of strings or chat message lists, in output order.
layer | integer | `1` | >= 0 | Decoder layer index.
position | string | `last` | only `last` | Only last is supported: the final prompt token.

## Placebo

Read-only measurements and graders have no intervention placebo; compare policies using the referee.

## When not to use it

Do not mistake this block output for the final normalized hidden state or an average over the sequence. Only position=last is supported; use another read primitive for a different position or representation.

## Implementation notes

1. Layer 0 means the first block, unlike the one-based hidden-state probe convention (`tools/__init__.py`, `residual`).
2. Capture the last token with a temporary hook and remove it in finally, even on failure (`backends/hf.py`, `HFSubject.read_residual`).
3. Equal-length buckets avoid padding effects; exact=True in the backend uses singleton reads (`backends/hf.py`, `HFSubject._batches`).

## Reference

ours

## Our numbers

Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component.

The doctor measured the backend operations used by this tool. These checks establish operation and restoration on the recorded inputs, not an isolated score gain or a component-level checker result.

model and revision | backend checks
--- | ---
Qwen/Qwen3.5-0.8B @ 2fc06364715b967f1860aea9cf38778875588b17 | read_residual fingerprint: PASS; read_residual cost: PASS; residual padding invariance: PASS
google/gemma-4-E2B-it @ 4adf15748de9e1a0097b6274cee9c15836c41c37 | read_residual fingerprint: PASS; read_residual cost: PASS; residual padding invariance: PASS
unsloth/Llama-3.2-3B-Instruct @ 006f5dcd1393c3add266de40994ba96225e9689d | read_residual fingerprint: PASS; read_residual cost: PASS; residual padding invariance: PASS

No stored-policy replay exercising this component is published.

No built-in search benchmark records are published for this component.
