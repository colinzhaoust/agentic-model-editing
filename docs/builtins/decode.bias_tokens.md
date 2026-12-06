# decode.bias_tokens

[tool source](../../src/agentic_model_editing/tools/__init__.py) · function `bias_tokens` · version 1-A

## What it does

Add fixed offsets to selected next-token logits during generation. Positive offsets encourage the selected tokens and negative offsets discourage them at every generation step. For example, a bias on B can change an A/B choice without reading intermediate activations.

## Use it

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

```text
A
```

## Parameters

parameter | type | default | bounds / choices | meaning
--- | --- | --- | --- | ---
biases | object | required |  | Map of single-token strings to additive logit biases.

## Placebo

No task-independent matched placebo is available. The referee records its absence and refuses an improvement claim.

## When not to use it

Do not pass multi-token strings or interpret a bias as a guaranteed complete answer. There is no matched placebo declared for this edit, so the standard referee cannot support an intervention claim from it alone.

## Implementation notes

1. Each token string must encode to one token; the fake vocabulary accepts only A and B (`backends/hf.py`, `HFSubject._token`; `backends/fake.py`, `FakeSubject.bias_logits`).
2. Offsets add to raw logits, including read.logits, and stack while active (`backends/hf.py`, `HFSubject._biased`).
3. The edit has no model-pass cost until a read or generation runs; undo removes its offsets (`backends/hf.py`, `HFSubject.bias_logits`).

## Reference

ours

## Our numbers

Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component.

The doctor measured the backend operations used by this tool. These checks establish operation and restoration on the recorded inputs, not an isolated score gain or a component-level checker result.

model and revision | backend checks
--- | ---
Qwen/Qwen3.5-0.8B @ 2fc06364715b967f1860aea9cf38778875588b17 | bias effect: PASS; bias restoration: PASS
google/gemma-4-E2B-it @ 4adf15748de9e1a0097b6274cee9c15836c41c37 | bias effect: PASS; bias restoration: PASS
unsloth/Llama-3.2-3B-Instruct @ 006f5dcd1393c3add266de40994ba96225e9689d | bias effect: PASS; bias restoration: PASS

No stored-policy replay exercising this component is published.

No built-in search benchmark records are published for this component.
