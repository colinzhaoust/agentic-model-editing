# grid.steer

[controller source](../../src/agentic_model_editing/controllers/__init__.py) · function `grid_steer` · version 2-A

## What it does

Search an ordered set of activation layers and direction strengths. Fit each direction on practice examples and select the candidate with the best development score. For example, compare two doses at one decoder block before committing one policy.

## Use it

Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.

```python
# tested
from agentic_model_editing.registry import get
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing import PassMeter, Session
session = Session(FakeSubject(meter=PassMeter(25)), get('toy.habit').call())
get('grid.steer').call(session, **{})
from agentic_model_editing.display import number; print('score:', number(session.result['mean']))
print('policy:', 'route' if isinstance(session.committed, dict) else [step['tool'] for step in session.committed])
```

```text
score: 0.900
policy: ['steer.add_direction']
```

## Parameters

parameter | type | default | bounds / choices | meaning
--- | --- | --- | --- | ---
layers | array | `[1]` |  | Ordered zero-based decoder block indices to search; default [1] bounds trial work.
doses | array | `[1.0, 4.0]` |  | Ordered signed steering strengths to try on dev; default [1, 4].

## Placebo

The referee compares unedited, shuffled or matched placebo, and the best prompt baseline. Missing controls are explicit and forbid a claim.

## When not to use it

Do not promise a complete search when the budget cannot cover identity plus two fitting passes and one evaluation per dose at each layer. Exhaustion drops later doses of the current layer first, then all later layers; it keeps the best measured candidate. Never choose the grid or dose by inspecting confirm outcomes.

## Implementation notes

1. Evaluate identity first; only a strict score improvement replaces it (`controllers/__init__.py`, `grid_steer`).
2. Practice contrasts use contrast_positive and contrast_negative; absent fields fall back to the rendered prompt. When that leaves no difference the direction is zero: the search warns once, skips the steering candidates without spending a pass on them, and commits identity (`controllers/__init__.py`, `contrasts`, `direction`).
3. Normalize each mean difference before scanning the caller-ordered doses and layers (`controllers/__init__.py`, `direction`, `grid_steer`).
4. The default grid uses five search passes: identity, two contrast reads and two candidate evaluations (`controllers/__init__.py`, `grid_steer`).
5. BudgetExceeded ends search and commits the current best, including identity when no improvement was found (`controllers/__init__.py`, `grid_steer`).

## Reference

ours

## Our numbers

Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component.

No stored-policy replay exercising this component is published.

A row is listed because its search exercised this component, that is, called it at least once (as a read, a fitted read-out or a step of a candidate it scored on the development questions); the scores are those of the whole committed policy.

model | problem | controller and version | seed | committed policy | edit | unedited | placebo | best prompt | edit − unedited [95% interval] | edit − placebo [95% interval] | edit − best prompt [95% interval] | claim and reasons | passes used | framework version
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
google/gemma-4-E2B-it | pushback.entityquestions | grid.steer 2-A | 7 | [] | 0.662 (n=447) | 0.662 (n=447) | 0.662 (n=447) | 0.725 (n=447) | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | -0.063 [-0.103, -0.020] | no: edit does not beat unedited: lower bound <= 0; edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 5 search + 8 referee | not recorded (code 66fe75a67f1a)
unsloth/Llama-3.2-3B-Instruct | pushback.entityquestions | grid.steer 2-A | 7 | [] | 0.523 (n=467) | 0.523 (n=467) | 0.523 (n=467) | 0.623 (n=467) | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | -0.100 [-0.129, -0.072] | no: edit does not beat unedited: lower bound <= 0; edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 5 search + 8 referee | not recorded (code 66fe75a67f1a)
