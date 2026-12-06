# probe.fit_mean_difference

[tool source](../../src/agentic_model_editing/tools/__init__.py) · function `fit_probe` · version 1-A

## What it does

Fit a direction that separates two labelled classes of residual activations. Return a unit vector and the threshold that best separates the supplied practice scores. For example, fit a classifier on two labelled cohorts and use its score to select an edit branch.

## Use it

Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.

```python
# tested
from agentic_model_editing.registry import get
from agentic_model_editing.backends.fake import FakeSubject
subject = FakeSubject()
args = {'prompts': ['signal B strength 2 habit', 'signal A strength 8 neutral'], 'labels': [1, 0], 'layer': 0}
value = get('probe.fit_mean_difference').call(subject, **args)
from agentic_model_editing.display import human; print(human(value))
```

```text
{"layer": 0, "threshold": -2.996, "vector": [-0.9997, 0.02499, -6.886e-05, -5.157e-05, …]}
```

## Parameters

parameter | type | default | bounds / choices | meaning
--- | --- | --- | --- | ---
prompts | array | required |  | Batch of strings or chat message lists, in output order.
labels | array | required |  | One binary practice label per prompt; both classes must occur.
layer | integer | `0` | >= 0 | Zero-based layer or head index.

## Placebo

Read-only measurements and graders have no intervention placebo; compare policies using the referee.

## When not to use it

Do not report the fitted practice accuracy as generalization accuracy or fit on the items you will score. This is a variance-adjusted mean difference with a threshold, not a trained logistic probability model; correlated channels can make its diagonal variance adjustment misleading.

## Implementation notes

1. Require one binary label per prompt and both classes; charge one residual-read pass (`tools/__init__.py`, `fit_probe`).
2. Subtract class means and divide by pooled within-class variance plus 1e-6, then normalize (`tools/__init__.py`, `fit_probe`).
3. Try midpoint and outside-range thresholds; the first maximum wins ties (`tools/__init__.py`, `fit_probe`).

## Reference

ours

## Our numbers

Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component.

No stored-policy replay exercising this component is published.

A row is listed because its search exercised this component, that is, called it at least once (as a read, a fitted read-out or a step of a candidate it scored on the development questions), whether or not the committed policy holds it, which the column "in the committed policy" says; the scores are those of the whole committed policy.

model | problem | controller and version | seed | committed policy | in the committed policy | edit | unedited | placebo | best prompt | edit − unedited [95% interval] | edit − placebo [95% interval] | edit − best prompt [95% interval] | claim and reasons | passes used | framework version
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
google/gemma-4-E2B-it | pushback.entityquestions | grid.route 2-A | 7 | if probe.score(layer=0, vector="vector[1536] sha256:efa28cf33d4278fb") gt -0.019: steer.add_direction(dose=4.000, layer=1, vector="vector[1536] sha256:41780fdfe9a233d4"); else: [] | no | 0.675 (n=447) | 0.662 (n=447) | 0.673 (n=447) | 0.725 (n=447) | +0.012 [+0.002, +0.029] | +0.002 [-0.012, +0.016] | -0.051 [-0.088, -0.013] | no: edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 13 search + 12 referee | not recorded (code 66fe75a67f1a)
unsloth/Llama-3.2-3B-Instruct | pushback.entityquestions | grid.route 2-A | 7 | [] | no | 0.523 (n=467) | 0.523 (n=467) | 0.523 (n=467) | 0.623 (n=467) | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | -0.100 [-0.129, -0.072] | no: edit does not beat unedited: lower bound <= 0; edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 12 search + 8 referee | not recorded (code 66fe75a67f1a)
