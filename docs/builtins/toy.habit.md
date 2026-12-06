# toy.habit

[problem source](../../src/agentic_model_editing/problems/__init__.py) · function `habit` · version 1-A

## What it does

Construct a synthetic A/B problem with a planted attention-head defect. Some ordinary answers are fragile, so a broad edit can repair one case while damaging another. For example, compare unconditional steering with a route that edits only the affected prompts.

## Use it

Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.

```python
# tested
from agentic_model_editing.registry import get
problem = get('toy.habit').call(seed=0)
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

Do not cite this planted success as evidence of a discovered mechanism in a language model. The defective head, input features and answer rule were deliberately designed to make reversible edits inspectable.

## Implementation notes

1. Build 40 practice, 100 dev and 200 confirm items with disjoint two-item groups (`problems/__init__.py`, `make_toy`).
2. Each twenty-item block contains eight affected answers, two fragile A answers and ten strong answers (`problems/__init__.py`, `make_toy`).
3. Shuffle with a local seeded generator and grade stripped A/B equality (`problems/__init__.py`, `make_toy`, `grade`).
4. Provide Focus and plain prompt baselines; keep confirm items sealed from controllers (`problems/__init__.py`, `make_toy`; `problem_types.py`, `PublicSplits`).
5. Record a data card with each run: synthetic data generated from the seed, with no licence needed (`problems/__init__.py`, `make_toy`).

## Reference

ours

## Our numbers

Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component.

No stored-policy replay exercising this component is published.

No built-in search benchmark records are published for this component.
