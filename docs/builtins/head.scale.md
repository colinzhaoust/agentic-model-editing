# head.scale

[tool source](../../src/agentic_model_editing/tools/__init__.py) · function `head_scale` · version 1-A

## What it does

Multiply the output slice of one attention head before the attention output projection mixes heads. This tests how changing that contribution affects later computation and replies. For example, factor=0 removes a head contribution while factor=1 is neutral.

## Use it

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

```text
B
```

## Parameters

parameter | type | default | bounds / choices | meaning
--- | --- | --- | --- | ---
layer | integer | `1` | >= 0 | Decoder layer index.
head | integer | `0` | >= 0 | Zero-based layer or head index.
factor | number | `0.0` | 0 to 2 | Head multiplier; one is neutral.

## Placebo

A seeded random direction preserves vector norm; head.scale instead selects another layer/head pair. This controls edit size or target count while changing the selected feature.

## When not to use it

Do not use this on an architecture whose doctor head-layout check is SKIP or FAIL. Do not claim a mechanism from one selected-head effect without the random-head placebo: many heads may change the same score when perturbed.

## Implementation notes

1. Layer and head indices are zero-based; factor is restricted to [0, 2] (`tools/__init__.py`, `head_scale`).
2. Scale a slice of the attention projection input, not an arbitrary residual slice (`backends/hf.py`, `HFSubject.scale_head`).
3. Only recognized projection layouts are supported, and widths must divide into the configured head count (`backends/hf.py`, `HFSubject.scale_head`).
4. The placebo chooses another valid layer/head pair when one exists, with the same factor (`tools/__init__.py`, `other_head`).

## Reference

ours

## Our numbers

Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component.

The doctor measured the backend operations used by this tool. These checks establish operation and restoration on the recorded inputs, not an isolated score gain or a component-level checker result.

model and revision | backend checks
--- | ---
Qwen/Qwen3.5-0.8B @ 2fc06364715b967f1860aea9cf38778875588b17 | head layout: SKIP
google/gemma-4-E2B-it @ 4adf15748de9e1a0097b6274cee9c15836c41c37 | head effect: PASS; head restoration: PASS; head layout: PASS
unsloth/Llama-3.2-3B-Instruct @ 006f5dcd1393c3add266de40994ba96225e9689d | head effect: PASS; head restoration: PASS; head layout: PASS

No stored-policy replay exercising this component is published.

No built-in search benchmark records are published for this component.
