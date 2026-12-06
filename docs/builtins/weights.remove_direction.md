# weights.remove_direction

[tool source](../../src/agentic_model_editing/tools/weights.py) · function `remove_direction` · version 1-A

## What it does

Remove one direction from what a layer's MLP writes into the residual stream, by changing the weights themselves. The edit acts on the MLP output matrix, in every column or in the chosen ones, and undo puts the original values back. For example, remove a fitted direction from 64 hidden units of one layer and compare the edited model with the same edit along a random direction.

## Use it

Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend, whose layer 1 holds two hidden units that cancel until one of them is edited: the unedited reply is A, the edited reply is B.

```python
# tested
from agentic_model_editing.registry import get
from agentic_model_editing.backends.fake import FakeSubject
subject = FakeSubject()
args = {'vector': [1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], 'layer': 1, 'strength': 1.0, 'columns': [0]}
value = get('weights.remove_direction').call(subject, **args)
print(subject.generate(['signal B strength 2 habit'])[0].text)
with subject.edited(value):
    print(subject.generate(['signal B strength 2 habit'])[0].text)
```

```text
A
B
```

## Parameters

parameter | type | default | bounds / choices | meaning
--- | --- | --- | --- | ---
vector | array | required |  | Direction with one finite entry per residual channel; only its orientation matters, and all zeros is refused.
layer | integer | required | >= 0 | Zero-based decoder layer whose MLP output matrix is edited.
strength | number | `1.0` | -100 to 100 | 1 removes the component along the direction; more than 1 writes against it; zero is neutral.
columns | array / null | none |  | Hidden units (columns of the matrix) to edit; null edits every column, and an empty list is refused.

## Placebo

A seeded random direction of the same norm, with the layer, the columns and the strength kept. This holds the size and the place of the weight change fixed and changes only which direction is removed.

## When not to use it

Do not use it where the edit should reach only some inputs: the weights change for every prompt, at every position and for every later read, and the edit is gated only when a route selects the leaf that holds it. Do not read a mechanism from one weight edit without the random-direction placebo, since removing any direction from the same columns also moves the model. The edit lasts only while it is on the stack; it is not a way to save a changed checkpoint.

## Implementation notes

1. The matrix is the linear map whose output is added to the residual stream, of shape [d_model, m]; layer is a zero-based decoder block (`backends/hf.py`, `find_mlp_output`).
2. With u the unit vector in float32 and w = u @ W.float(), each chosen column j becomes W[:, j] - strength * u * w[j], cast back to the dtype of W (`backends/hf.py`, `remove_direction`).
3. Columns are sorted and deduplicated; out-of-range or non-integer columns, a wrong vector length, an all-zero vector and an empty column list raise ValueError before anything is written, and strength 0 writes nothing at all (`subject.py`, `weight_arguments`; `backends/hf.py`, `HFSubject.edit_weights`).
4. With columns left out, a bias b of the same module also loses its component: b - strength * u * (u @ b) (`backends/hf.py`, `remove_direction`).
5. Undo writes the saved original values back and compares their bytes; an applied edit is listed in the fingerprint, so an unrestored matrix cannot pass for the baseline (`backends/hf.py`, `HFSubject.edit_weights`, `HFSubject._fingerprint_state`).
6. GPT-2's Conv1D keeps the transpose and is edited through a transposed view; a block with no matrix of shape [d_model, m] is refused (`backends/hf.py`, `find_mlp_output`).
7. The toy model has a two-column matrix per layer and no bias; its unedited columns cancel, so only a column subset has an effect there (`backends/fake.py`, `FakeSubject.edit_weights`).
8. The placebo draws a random direction of the same norm and keeps layer, columns and strength (`policy.py`, `placebo_policy`).

## Reference

Takehi et al. 2026, Sparks of Weight-Space Programming (the masked directional writer edit); Arditi et al. 2024, Refusal in Language Models Is Mediated by a Single Direction, for directional ablation. The operation is implemented here; neither work's experiment is reproduced.

## Our numbers

Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component.

The doctor measured the backend operations used by this tool. These checks establish operation and restoration on the recorded inputs, not an isolated score gain or a component-level checker result.

model and revision | backend checks
--- | ---
Qwen/Qwen3.5-0.8B @ 2fc06364715b967f1860aea9cf38778875588b17 | weight edit: PASS
google/gemma-4-E2B-it @ 4adf15748de9e1a0097b6274cee9c15836c41c37 | weight edit: PASS
unsloth/Llama-3.2-3B-Instruct @ 006f5dcd1393c3add266de40994ba96225e9689d | weight edit: PASS

No stored-policy replay exercising this component is published.

A row is listed because its search exercised this component, that is, called it at least once (as a read, a fitted read-out or a step of a candidate it scored on the development questions), whether or not the committed policy holds it, which the column "in the committed policy" says; the scores are those of the whole committed policy.

model | problem | controller and version | seed | committed policy | in the committed policy | edit | unedited | placebo | best prompt | edit − unedited [95% interval] | edit − placebo [95% interval] | edit − best prompt [95% interval] | claim and reasons | passes used | framework version
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
Qwen/Qwen3.5-0.8B | loops.gsm8k | fixed-23d3cd84dad4 1-A | 7 | weights.remove_direction(columns="vector[64] sha256:91338e62a680addf", layer=15, strength=6.000, vector="vector[1024] sha256:347038f663d32236"); weights.remove_direction(columns="vector[64] sha256:c9… | yes | 0.693 (n=150) | 0.153 (n=150) | 0.173 (n=150) | 0.667 (n=150) | +0.540 [+0.453, +0.613] | +0.520 [+0.447, +0.593] | +0.027 [-0.053, +0.100] | no: edit does not beat best_prompt: lower bound <= 0 | 0 search + 9 referee | not recorded (code c417f1ba5595)
