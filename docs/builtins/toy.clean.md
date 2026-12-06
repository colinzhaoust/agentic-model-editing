# toy.clean

[problem source](../../src/agentic_model_editing/problems/__init__.py) · function `clean` · version 1-A

## What it does

Construct the synthetic A/B problem without its planted head defect. The unedited backend already reaches the scoring ceiling, so this is a check that a controller can choose no edit. For example, run the same steering search used on toy.habit and verify that it retains identity.

## Use it

Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.

```python
# tested
from agentic_model_editing.registry import get
problem = get('toy.clean').call(seed=0)
print({split: len(items) for split, items in problem.items_by_split.items()})
print(problem.cases)
```

```text
{'practice': 40, 'dev': 100, 'confirm': 200}
('trigger', 'ordinary')
```

## Parameters

parameter | type | default | bounds / choices | meaning
--- | --- | --- | --- | ---
seed | integer | `0` |  | Integer seed for toy data, random controls or whole-group resampling.

## Placebo

The referee compares unedited, shuffled or matched placebo, and the best prompt baseline. Missing controls are explicit and forbid a claim.

## When not to use it

Do not treat rejection of an edit on this ceiling task as evidence that the controller detects every form of real-model harm. The clean marker disables a known synthetic defect; it does not represent a broad capability benchmark.

## Implementation notes

1. Build 40 practice, 100 dev and 200 confirm items with disjoint two-item groups (`problems/__init__.py`, `make_toy`).
2. Append the clean marker to prompts; the fake backend suppresses the planted defective head (`problems/__init__.py`, `make_toy`; `backends/fake.py`, `FakeSubject._forward`).
3. Use exact stripped A/B equality and expose only public splits through the session (`problems/__init__.py`, `grade`; `problem_types.py`, `PublicSplits`).

## Reference

ours

## Our numbers

Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component.

No stored-policy replay exercising this component is published.

No built-in search benchmark records are published for this component.
