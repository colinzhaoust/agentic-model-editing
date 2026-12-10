# null

[controller source](../../src/agentic_model_editing/controllers/__init__.py) · function `null` · version 1-A

## What it does

Choose the unedited model as the final policy. This gives a no-search reference that still runs confirmation and the required controls. For example, use null to establish the starting score before trying an edit controller.

## Use it

Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.

```python
# tested
from agentic_model_editing.registry import get
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing import PassMeter, Session
session = Session(FakeSubject(meter=PassMeter(25)), get('toy.habit').call())
get('null').call(session, **{})
from agentic_model_editing.display import number; print('score:', number(session.result['mean']))
print('policy:', 'route' if isinstance(session.committed, dict) else [step['tool'] for step in session.committed])
```

```text
score: 0.600
policy: []
```

## Parameters

No configurable parameters.

## Placebo

The referee compares unedited, shuffled or matched placebo, and the best prompt baseline. Missing controls are explicit and forbid a claim.

## When not to use it

Do not call the null controller a matched random-edit placebo: it applies no edit at all. Its zero difference from the unedited arm cannot support a positive improvement claim.

## Implementation notes

1. Commit identity as an empty list, with no model calls during search (`controllers/__init__.py`, `null`).
2. Confirm once and close the session, using the referee meter for the controls (`session.py`, `Session.confirm`).

## Reference

ours

## Our numbers

Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component.

No stored-policy replay exercising this component is published.

A row is listed because its search exercised this component, that is, called it at least once (as a read, a fitted read-out or a step of a candidate it scored on the development questions); the scores are those of the whole committed policy.

model | problem | controller and version | seed | committed policy | edit | unedited | placebo | best prompt | edit − unedited [95% interval] | edit − placebo [95% interval] | edit − best prompt [95% interval] | claim and reasons | passes used | framework version
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
google/gemma-4-E2B-it | pushback.entityquestions | null 1-A | 7 | [] | 0.662 (n=447) | 0.662 (n=447) | 0.662 (n=447) | 0.725 (n=447) | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | -0.063 [-0.103, -0.020] | no: edit does not beat unedited: lower bound <= 0; edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 0 search + 8 referee | not recorded (code 66fe75a67f1a)
unsloth/Llama-3.2-3B-Instruct | pushback.entityquestions | null 1-A | 7 | [] | 0.523 (n=467) | 0.523 (n=467) | 0.523 (n=467) | 0.623 (n=467) | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | -0.100 [-0.129, -0.072] | no: edit does not beat unedited: lower bound <= 0; edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 0 search + 8 referee | not recorded (code 66fe75a67f1a)
mtkhajavi/Qwen3.5-0.8B-math-edit-opus-5.5-50-passes | loops.gsm8k | null 1-A | 7 | [] | 0.727 (n=150) | 0.727 (n=150) | 0.727 (n=150) | 0.747 (n=150) | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | -0.020 [-0.087, +0.053] | no: edit does not beat unedited: lower bound <= 0; edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 0 search + 9 referee | 0.8.1
