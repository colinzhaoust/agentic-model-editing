# paired.no_harm

[referee source](../../src/agentic_model_editing/referees/__init__.py) · function `no_harm` · version 1-A

## What it does

Require improvement over three controls and check a protected set for loss. The protected comparison must have a nonnegative paired interval lower bound. For example, test a task improvement while retaining performance on a separate capability problem.

## Use it

Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.

```python
# tested
from agentic_model_editing.registry import get
from agentic_model_editing.stats import Arm
arms = {name: Arm([1.] * 30) for name in ('edit', 'unedited', 'placebo', 'best_prompt')}
verdict = get('paired.no_harm').call(arms, [str(i) for i in range(30)])
from agentic_model_editing.display import human; print(human(verdict['comparisons']))
print('claim:', verdict['claim'])
```

```text
{"best_prompt": {"difference": 0.000, "interval": [0.000, 0.000]}, "placebo": {"difference": 0.000, "interval": [0.000, 0.000]}, "unedited": {"difference": 0.000, "interval": [0.000, 0.000]}}
claim: False
```

## Parameters

parameter | type | default | bounds / choices | meaning
--- | --- | --- | --- | ---
seed | integer | `0` |  | Integer seed for toy data, random controls or whole-group resampling.
score | string | `mean` |  | mean weights items equally; mean_over_cases weights represented cases equally.
min_groups | integer | `30` | >= 1 | Minimum independent groups required to support a claim.

## Placebo

The referee compares unedited, shuffled or matched placebo, and the best prompt baseline. Missing controls are explicit and forbid a claim.

## When not to use it

Do not describe the result as protection of a second task unless protected arms were supplied: otherwise the check falls back to the main confirm arms. A nonnegative interval on these examples does not establish safety on unmeasured capabilities.

## Implementation notes

1. Apply all three benefit checks before adding the protection requirement (`referees/__init__.py`, `no_harm`; `stats.py`, `compare_arms`).
2. Use protected_edit and protected_unedited when present, otherwise edit and unedited (`referees/__init__.py`, `no_harm`).
3. Resample protected groups with the configured scoring mode; allow a zero lower bound for no harm but require positive bounds for benefit (`referees/__init__.py`, `no_harm`).

## Reference

ours

## Our numbers

Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component.

No stored-policy replay exercising this component is published.

No built-in search benchmark records are published for this component.
