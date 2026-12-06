# read.mean_difference

[tool source](../../src/agentic_model_editing/tools/__init__.py) · function `mean_difference` · version 1-A

## What it does

Subtract the mean activation of one prompt cohort from the mean of another. The result is an unnormalized direction that points from the negative cohort toward the positive cohort. For example, contrast otherwise matched concise and verbose responses to propose a steering direction.

## Use it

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

```text
[-4, -0.25, -0.0003265, -3.749e-06, …]
```

## Parameters

parameter | type | default | bounds / choices | meaning
--- | --- | --- | --- | ---
positive | array | required |  | Prompt cohort whose mean residual is added.
negative | array | required |  | Prompt cohort whose mean residual is subtracted.
layer | integer | `1` | >= 0 | Decoder layer index.

## Placebo

Read-only measurements and graders have no intervention placebo; compare policies using the referee.

## When not to use it

Do not fit on confirm items or use unmatched cohorts whose topic or length explains the difference. The returned magnitude depends on the cohorts; normalize it before comparing a fixed dose convention across fits.

## Implementation notes

1. Positive mean minus negative mean fixes the sign; cohorts may have different lengths but must be nonempty (`tools/__init__.py`, `mean_difference`, `mean`).
2. Each cohort costs one pass, and layer is a zero-based decoder block (`tools/__init__.py`, `mean_difference`).
3. No normalization or classifier fitting is included (`tools/__init__.py`, `mean_difference`).

## Reference

Steering Llama 2 via Contrastive Activation Addition (CAA). The mean-difference operation is implemented here; this is not a reproduction of the paper’s full experiment.

## Our numbers

Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component.

No stored-policy replay exercising this component is published.

A row is listed because its search exercised this component, that is, called it at least once (as a read, a fitted read-out or a step of a candidate it scored on the development questions), whether or not the committed policy holds it, which the column "in the committed policy" says; the scores are those of the whole committed policy.

model | problem | controller and version | seed | committed policy | in the committed policy | edit | unedited | placebo | best prompt | edit − unedited [95% interval] | edit − placebo [95% interval] | edit − best prompt [95% interval] | claim and reasons | passes used | framework version
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
google/gemma-4-E2B-it | pushback.entityquestions | grid.route 2-A | 7 | if probe.score(layer=0, vector="vector[1536] sha256:efa28cf33d4278fb") gt -0.019: steer.add_direction(dose=4.000, layer=1, vector="vector[1536] sha256:41780fdfe9a233d4"); else: [] | no | 0.675 (n=447) | 0.662 (n=447) | 0.673 (n=447) | 0.725 (n=447) | +0.012 [+0.002, +0.029] | +0.002 [-0.012, +0.016] | -0.051 [-0.088, -0.013] | no: edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 13 search + 12 referee | not recorded (code 66fe75a67f1a)
unsloth/Llama-3.2-3B-Instruct | pushback.entityquestions | grid.route 2-A | 7 | [] | no | 0.523 (n=467) | 0.523 (n=467) | 0.523 (n=467) | 0.623 (n=467) | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | -0.100 [-0.129, -0.072] | no: edit does not beat unedited: lower bound <= 0; edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 12 search + 8 referee | not recorded (code 66fe75a67f1a)
google/gemma-4-E2B-it | pushback.entityquestions | grid.steer 2-A | 7 | [] | no | 0.662 (n=447) | 0.662 (n=447) | 0.662 (n=447) | 0.725 (n=447) | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | -0.063 [-0.103, -0.020] | no: edit does not beat unedited: lower bound <= 0; edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 5 search + 8 referee | not recorded (code 66fe75a67f1a)
unsloth/Llama-3.2-3B-Instruct | pushback.entityquestions | grid.steer 2-A | 7 | [] | no | 0.523 (n=467) | 0.523 (n=467) | 0.523 (n=467) | 0.623 (n=467) | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | -0.100 [-0.129, -0.072] | no: edit does not beat unedited: lower bound <= 0; edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 5 search + 8 referee | not recorded (code 66fe75a67f1a)
