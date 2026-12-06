# fixed

[controller source](../../src/agentic_model_editing/controllers/__init__.py) · function `fixed` · version 1-A

## What it does

Commit a supplied policy without searching for a better one. Confirmation still evaluates the policy and its controls on held-out items. For example, pass a saved route policy to compare it with the unedited model.

## Use it

Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.

```python
# tested
from agentic_model_editing.registry import get
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing import PassMeter, Session
session = Session(FakeSubject(meter=PassMeter(25)), get('toy.habit').call())
get('fixed').call(session, **{'policy': []})
from agentic_model_editing.display import number; print('score:', number(session.result['mean']))
print('policy:', 'route' if isinstance(session.committed, dict) else [step['tool'] for step in session.committed])
```

```text
score: 0.600
policy: []
```

## Parameters

parameter | type | default | bounds / choices | meaning
--- | --- | --- | --- | ---
policy | array / object / string | required |  | Edit list, nested route, or policy-file path resolved before commitment.

## Placebo

The referee compares unedited, shuffled or matched placebo, and the best prompt baseline. Missing controls are explicit and forbid a claim.

## When not to use it

Do not use a fixed-policy replay as evidence that a controller discovered the policy within the stated budget. Parameters chosen on confirm data remain contaminated even when this controller spends zero search passes.

## Implementation notes

1. Accept a list of edit steps, a nested route, or a policy filename (`controllers/__init__.py`, `fixed`).
2. Resolve file references before validating and copying the policy (`policy.py`, `load_policy`; `session.py`, `Session.commit`).
3. Spend zero controller passes; confirmation uses a separate referee meter (`session.py`, `Session.confirm`).

## Reference

ours

## Our numbers

Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component.

No stored-policy replay exercising this component is published.

A row is listed because its search exercised this component, that is, called it at least once (as a read, a fitted read-out or a step of a candidate it scored on the development questions); the scores are those of the whole committed policy.

model | problem | controller and version | seed | committed policy | edit | unedited | placebo | best prompt | edit − unedited [95% interval] | edit − placebo [95% interval] | edit − best prompt [95% interval] | claim and reasons | passes used | framework version
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
Qwen/Qwen3.5-0.8B | loops.gsm8k | fixed-23d3cd84dad4 1-A | 7 | weights.remove_direction(columns="vector[64] sha256:91338e62a680addf", layer=15, strength=6.000, vector="vector[1024] sha256:347038f663d32236"); weights.remove_direction(columns="vector[64] sha256:c9… | 0.693 (n=150) | 0.153 (n=150) | 0.173 (n=150) | 0.667 (n=150) | +0.540 [+0.453, +0.613] | +0.520 [+0.447, +0.593] | +0.027 [-0.053, +0.100] | no: edit does not beat best_prompt: lower bound <= 0 | 0 search + 9 referee | not recorded (code c417f1ba5595)
