# steer.project_out

[tool source](../../src/agentic_model_editing/tools/__init__.py) · function `project_out` · version 1-A

## What it does

Remove the part of each activation that lies along a supplied direction. The removed amount depends on that activation rather than on a fixed additive dose. For example, remove one fitted representation direction before generating a reply.

## Use it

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

```text
A
```

## Parameters

parameter | type | default | bounds / choices | meaning
--- | --- | --- | --- | ---
vector | array | required |  | Direction with one finite entry per residual channel.
layer | integer | `1` | >= 0 | Decoder layer index.

## Placebo

A seeded random direction preserves vector norm; head.scale instead selects another layer/head pair. This controls edit size or target count while changing the selected feature.

## When not to use it

Do not interpret projection removal as proof that a direction contains only one concept. It removes any signal aligned with that direction, including useful information, and a zero direction removes nothing.

## Implementation notes

1. Normalize the direction; subtract its activation-specific projection (`backends/hf.py`, `HFSubject.edit_residual`).
2. Transform every position at the chosen zero-based block (`backends/hf.py`, `HFSubject.edit_residual`).
3. A zero vector is neutral; the placebo keeps the original norm but randomizes orientation (`subject.py`, `residual_arguments`; `policy.py`, `placebo_policy`).

## Reference

Refusal in Language Models Is Mediated by a Single Direction, for directional ablation; this is a general projection primitive.

## Our numbers

Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component.

The doctor measured the backend operations used by this tool. These checks establish operation and restoration on the recorded inputs, not an isolated score gain or a component-level checker result.

model and revision | backend checks
--- | ---
Qwen/Qwen3.5-0.8B @ 2fc06364715b967f1860aea9cf38778875588b17 | project_out effect: PASS; project_out restoration: PASS
google/gemma-4-E2B-it @ 4adf15748de9e1a0097b6274cee9c15836c41c37 | project_out effect: PASS; project_out restoration: PASS
unsloth/Llama-3.2-3B-Instruct @ 006f5dcd1393c3add266de40994ba96225e9689d | project_out effect: PASS; project_out restoration: PASS

No stored-policy replay exercising this component is published.

No built-in search benchmark records are published for this component.
