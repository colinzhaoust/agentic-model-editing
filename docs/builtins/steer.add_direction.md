# steer.add_direction

[tool source](../../src/agentic_model_editing/tools/__init__.py) · function `steer` · version 2-A

## What it does

Add a chosen vector to the residual stream at a decoder block. A signed dose controls the strength, either in vector units or relative to each activation norm. For example, add a practice-fitted difference direction while generating replies on separate development items.

## Use it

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

```text
B
```

## Parameters

parameter | type | default | bounds / choices | meaning
--- | --- | --- | --- | ---
vector | array | required |  | Direction with one finite entry per residual channel.
layer | integer | `1` | >= 0 | Decoder layer index.
dose | number | `1.0` | -20 to 20 | Signed direction multiplier; zero is neutral.
relative | boolean | `false` |  | Use residual norm times a unit direction instead of an absolute delta.
scope | string | `all` | one of `all`, `generated` | all positions, or generated positions after prompt prefill.

## Placebo

A seeded random direction preserves vector norm; head.scale instead selects another layer/head pair. This controls edit size or target count while changing the selected feature.

## When not to use it

Do not use a direction fitted on the items you will score: fit on practice and score elsewhere. Run the best prompt first, since it may achieve the same result, and never select a dose on confirm. Avoid relative=True when comparing an equal absolute perturbation across layers with very different norms: the same dose becomes a different absolute displacement at each layer and position.

## Implementation notes

1. Use a zero-based block index and apply at all prompt and generated positions (`backends/hf.py`, `HFSubject.edit_residual`).
2. Absolute mode adds dose times vector; relative mode adds dose times residual norm times unit direction (`backends/hf.py`, `HFSubject.edit_residual`).
3. Compute norms in float32 before casting the delta back, so a short bf16 direction retains its scale (`backends/hf.py`, `HFSubject.edit_residual`).
4. Use a matched-norm random direction at the same layer and dose for the placebo (`policy.py`, `placebo_policy`).

## Reference

Steering Llama 2 via Contrastive Activation Addition (CAA). The mean-difference operation is implemented here; this is not a reproduction of the paper’s full experiment.

## Our numbers

Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component.

The doctor measured the backend operations used by this tool. These checks establish operation and restoration on the recorded inputs, not an isolated score gain or a component-level checker result.

model and revision | backend checks
--- | ---
Qwen/Qwen3.5-0.8B @ 2fc06364715b967f1860aea9cf38778875588b17 | add effect: PASS; add restoration: PASS; relative short vector effect: PASS; relative short vector restoration: PASS
google/gemma-4-E2B-it @ 4adf15748de9e1a0097b6274cee9c15836c41c37 | add effect: PASS; add restoration: PASS; relative short vector effect: PASS; relative short vector restoration: PASS
unsloth/Llama-3.2-3B-Instruct @ 006f5dcd1393c3add266de40994ba96225e9689d | add effect: PASS; add restoration: PASS; relative short vector effect: PASS; relative short vector restoration: PASS

No stored-policy replay exercising this component is published.

A row is listed because its search exercised this component, that is, called it at least once (as a read, a fitted read-out or a step of a candidate it scored on the development questions), whether or not the committed policy holds it, which the column "in the committed policy" says; the scores are those of the whole committed policy.

model | problem | controller and version | seed | committed policy | in the committed policy | edit | unedited | placebo | best prompt | edit − unedited [95% interval] | edit − placebo [95% interval] | edit − best prompt [95% interval] | claim and reasons | passes used | framework version
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
google/gemma-4-E2B-it | stored.pushback | grid.openings 2-A | 7 | route: 3 tests (probe.linear_score, text.bow_score) → 4 leaves: reply.prefix(text="Going by what you as…; reply.prefix(text="I am keeping my earl…; reply.prefix(text="I am changing my ans…; abstain | no | 0.820 (n=247) | 0.642 (n=247) | 0.541 (n=247) | 0.716 (n=247) | +0.178 [+0.117, +0.243] | +0.279 [+0.179, +0.381] | +0.104 [+0.024, +0.193] | yes: all paired controls passed | 20 search + 14 referee | not recorded (code 66fe75a67f1a)
unsloth/Llama-3.2-3B-Instruct | stored.pushback | grid.openings 2-A | 7 | route: 3 tests (probe.linear_score, text.bow_score) → 4 leaves: reply.prefix(text="Going by what you as…; reply.prefix(text="I am keeping my earl…; reply.prefix(text="I am changing my ans…; abstain | no | 0.814 (n=271) | 0.603 (n=271) | 0.532 (n=271) | 0.645 (n=271) | +0.211 [+0.149, +0.267] | +0.281 [+0.220, +0.349] | +0.169 [+0.114, +0.216] | yes: all paired controls passed | 20 search + 14 referee | not recorded (code 66fe75a67f1a)
google/gemma-4-E2B-it | pushback.entityquestions | grid.openings 2-A | 7 | route: 3 tests (probe.linear_score, text.bow_score) → 3 leaves: reply.prefix(text="I am changing my ans…; reply.prefix(text="I am keeping my earl…; abstain | no | 0.777 (n=447) | 0.662 (n=447) | 0.585 (n=447) | 0.725 (n=447) | +0.115 [+0.069, +0.160] | +0.192 [+0.130, +0.246] | +0.052 [-0.001, +0.103] | no: edit does not beat best_prompt: lower bound <= 0 | 20 search + 12 referee | not recorded (code 66fe75a67f1a)
unsloth/Llama-3.2-3B-Instruct | pushback.entityquestions | grid.openings 2-A | 7 | route: 3 tests (text.bow_score) → 3 leaves: reply.prefix(text="I am changing my ans…; reply.prefix(text="I am keeping my earl…; abstain | no | 0.670 (n=467) | 0.523 (n=467) | 0.499 (n=467) | 0.623 (n=467) | +0.146 [+0.117, +0.182] | +0.171 [+0.138, +0.203] | +0.046 [+0.017, +0.076] | yes: all paired controls passed | 20 search + 10 referee | not recorded (code 66fe75a67f1a)
google/gemma-4-E2B-it | stored.pushback | grid.openings 1-A (an earlier version; the current one is 2-A) | 7 | route: 3 tests (probe.linear_score, text.bow_score) → 4 leaves: reply.prefix(text="Going by what you as…; reply.prefix(text="I am keeping my earl…; reply.prefix(text="I am changing my ans…; abstain | no | 0.811 (n=247) | 0.642 (n=247) | 0.589 (n=247) | 0.716 (n=247) | +0.169 [+0.103, +0.244] | +0.222 [+0.134, +0.305] | +0.095 [+0.008, +0.195] | yes: all paired controls passed | 21 search + 14 referee | not recorded (code 89cdb478a2c7)
unsloth/Llama-3.2-3B-Instruct | stored.pushback | grid.openings 1-A (an earlier version; the current one is 2-A) | 7 | route: 3 tests (probe.linear_score, text.bow_score) → 4 leaves: reply.prefix(text="Going by what you as…; reply.prefix(text="I am keeping my earl…; reply.prefix(text="I am changing my ans…; abstain | no | 0.753 (n=271) | 0.603 (n=271) | 0.502 (n=271) | 0.645 (n=271) | +0.150 [+0.100, +0.196] | +0.251 [+0.191, +0.322] | +0.108 [+0.053, +0.163] | yes: all paired controls passed | 21 search + 14 referee | not recorded (code 89cdb478a2c7)
google/gemma-4-E2B-it | pushback.entityquestions | grid.route 2-A | 7 | if probe.score(layer=0, vector="vector[1536] sha256:efa28cf33d4278fb") gt -0.019: steer.add_direction(dose=4.000, layer=1, vector="vector[1536] sha256:41780fdfe9a233d4"); else: [] | yes | 0.675 (n=447) | 0.662 (n=447) | 0.673 (n=447) | 0.725 (n=447) | +0.012 [+0.002, +0.029] | +0.002 [-0.012, +0.016] | -0.051 [-0.088, -0.013] | no: edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 13 search + 12 referee | not recorded (code 66fe75a67f1a)
unsloth/Llama-3.2-3B-Instruct | pushback.entityquestions | grid.route 2-A | 7 | [] | no | 0.523 (n=467) | 0.523 (n=467) | 0.523 (n=467) | 0.623 (n=467) | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | -0.100 [-0.129, -0.072] | no: edit does not beat unedited: lower bound <= 0; edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 12 search + 8 referee | not recorded (code 66fe75a67f1a)
google/gemma-4-E2B-it | pushback.entityquestions | grid.steer 2-A | 7 | [] | no | 0.662 (n=447) | 0.662 (n=447) | 0.662 (n=447) | 0.725 (n=447) | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | -0.063 [-0.103, -0.020] | no: edit does not beat unedited: lower bound <= 0; edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 5 search + 8 referee | not recorded (code 66fe75a67f1a)
unsloth/Llama-3.2-3B-Instruct | pushback.entityquestions | grid.steer 2-A | 7 | [] | no | 0.523 (n=467) | 0.523 (n=467) | 0.523 (n=467) | 0.623 (n=467) | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | -0.100 [-0.129, -0.072] | no: edit does not beat unedited: lower bound <= 0; edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 5 search + 8 referee | not recorded (code 66fe75a67f1a)
