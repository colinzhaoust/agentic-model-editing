# steer.scale_along

[tool source](../../src/agentic_model_editing/tools/__init__.py) · function `scale_along` · version 1-A

## What it does

Multiply each activation component along a direction by a chosen factor. Leave the orthogonal component unchanged, allowing attenuation, amplification or sign reversal along that axis. For example, value=0 removes the projection and value=1 leaves it unchanged.

## Use it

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

```text
A
```

## Parameters

parameter | type | default | bounds / choices | meaning
--- | --- | --- | --- | ---
vector | array | required |  | Direction with one finite entry per residual channel.
layer | integer | `1` | >= 0 | Decoder layer index.
value | number | `0.0` |  | Multiplier for the activation component along the direction.

## Placebo

A seeded random direction preserves vector norm; head.scale instead selects another layer/head pair. This controls edit size or target count while changing the selected feature.

## When not to use it

Do not interpret value as an additive dose: it scales the projection already present in each activation. Large or negative factors can amplify or reverse unrelated information that shares the direction.

## Implementation notes

1. Normalize the direction, so its original magnitude does not set the effect (`backends/hf.py`, `HFSubject.edit_residual`).
2. Compute target=value times the current projection and add the difference (`backends/hf.py`, `HFSubject.edit_residual`).
3. Apply at all positions with float32 projection arithmetic before casting back (`backends/hf.py`, `HFSubject.edit_residual`).

## Reference

ours

## Our numbers

Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component.

The doctor measured the backend operations used by this tool. These checks establish operation and restoration on the recorded inputs, not an isolated score gain or a component-level checker result.

model and revision | backend checks
--- | ---
Qwen/Qwen3.5-0.8B @ 2fc06364715b967f1860aea9cf38778875588b17 | scale_along effect: PASS; scale_along restoration: PASS
google/gemma-4-E2B-it @ 4adf15748de9e1a0097b6274cee9c15836c41c37 | scale_along effect: PASS; scale_along restoration: PASS
unsloth/Llama-3.2-3B-Instruct @ 006f5dcd1393c3add266de40994ba96225e9689d | scale_along effect: PASS; scale_along restoration: PASS

No stored-policy replay exercising this component is published.

No built-in search benchmark records are published for this component.
