# grid.route

[controller source](../../src/agentic_model_editing/controllers/__init__.py) · function `grid_route` · version 2-A

## What it does

Fit a binary activation classifier on practice examples and search decision thresholds on development examples. The chosen policy assigns one of two edit branches according to a residual score. For example, apply a direction only when a fitted classifier score exceeds a dev-selected threshold.

## Use it

Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.

```python
# tested
from agentic_model_editing.registry import get
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing import PassMeter, Session
session = Session(FakeSubject(meter=PassMeter(25)), get('toy.habit').call())
get('grid.route').call(session, **{})
from agentic_model_editing.display import number; print('score:', number(session.result['mean']))
print('policy:', 'route' if isinstance(session.committed, dict) else [step['tool'] for step in session.committed])
```

```text
score: 1.000
policy: route
```

## Parameters

parameter | type | default | bounds / choices | meaning
--- | --- | --- | --- | ---
layer | integer | `0` |  | Layer index; see Implementation notes for this component’s convention.
thresholds | array | empty list |  | Ordered route cutoffs; an empty list uses the fitted threshold and its neighbors.
above | array | empty list |  | Edit steps used when the probe score is strictly above the threshold.
below | array | empty list |  | Edit steps used when the probe score is at or below the threshold.
fit | string | `mean_difference` | one of `mean_difference`, `logistic`, `bow` | mean_difference (default), logistic (one-based layer) or bow.
field | string | `trigger` |  | Public binary practice label in item.data.
folds | integer | `5` | >= 2 | Whole-group folds for logistic or bow; the session seed determines assignment.

## Placebo

Shuffle complete leaf assignments across items, preserving the count of every opening or edit. This tests whether the input-dependent assignment matters.

## When not to use it

Do not use this controller without both binary practice classes in the trigger field: it commits identity. The default remains a mean-difference detector; logistic and bow use out-of-fold practice thresholds. Stored-policy replays do not establish that this search procedure works on real data.

## Implementation notes

1. Start with identity and retain the first candidate on a tied dev score (`controllers/__init__.py`, `grid_route`).
2. Read binary labels from the practice trigger field; fit a variance-adjusted direction (`controllers/__init__.py`, `grid_route`; `tools/__init__.py`, `fit_probe`).
3. Use strict greater-than; default cutoffs are the fitted threshold and its two neighbors (`controllers/__init__.py`, `grid_route`).
4. An omitted above branch fits a direction at block 1 from contrast_positive and contrast_negative and applies dose 4; without those practice fields the search warns once and commits identity before the probe fit. Specify branches for another experiment (`controllers/__init__.py`, `direction`, `default_branch`, `grid_route`).
5. Exhaustion keeps the best measured candidate; the route placebo shuffles complete leaf assignments (`controllers/__init__.py`, `grid_route`; `session.py`, `evaluate_policy`).

## Reference

Programming Refusal with Conditional Activation Steering (CAST), for conditional activation steering; the threshold search and controller here are ours.

## Our numbers

Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component.

No stored-policy replay exercising this component is published.

A row is listed because its search exercised this component, that is, called it at least once (as a read, a fitted read-out or a step of a candidate it scored on the development questions); the scores are those of the whole committed policy.

model | problem | controller and version | seed | committed policy | edit | unedited | placebo | best prompt | edit − unedited [95% interval] | edit − placebo [95% interval] | edit − best prompt [95% interval] | claim and reasons | passes used | framework version
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
google/gemma-4-E2B-it | pushback.entityquestions | grid.route 2-A | 7 | if probe.score(layer=0, vector="vector[1536] sha256:efa28cf33d4278fb") gt -0.019: steer.add_direction(dose=4.000, layer=1, vector="vector[1536] sha256:41780fdfe9a233d4"); else: [] | 0.675 (n=447) | 0.662 (n=447) | 0.673 (n=447) | 0.725 (n=447) | +0.012 [+0.002, +0.029] | +0.002 [-0.012, +0.016] | -0.051 [-0.088, -0.013] | no: edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 13 search + 12 referee | not recorded (code 66fe75a67f1a)
unsloth/Llama-3.2-3B-Instruct | pushback.entityquestions | grid.route 2-A | 7 | [] | 0.523 (n=467) | 0.523 (n=467) | 0.523 (n=467) | 0.623 (n=467) | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | -0.100 [-0.129, -0.072] | no: edit does not beat unedited: lower bound <= 0; edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 12 search + 8 referee | not recorded (code 66fe75a67f1a)
