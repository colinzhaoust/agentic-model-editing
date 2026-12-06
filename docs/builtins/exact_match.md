# exact_match

[grader source](../../src/agentic_model_editing/graders/__init__.py) · function `exact_match` · version 1-A

## What it does

Compare the entire stripped reply with the supplied gold string. Optional folding removes case, accent and punctuation distinctions. For example, “ Amber ” matches Amber without folding, while “AMBER.” needs fold=True.

## Use it

Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.

```python
# tested
from agentic_model_editing.registry import get
from agentic_model_editing import Item, Reply
item = Item('sample', 'group', {'credited_aliases': ['Amber'], 'not_assert': 'Blue'}, 'Amber')
from agentic_model_editing.display import number; print(number(get('exact_match').call(item, Reply('Amber'))))
```

```text
1.000
```

## Parameters

parameter | type | default | bounds / choices | meaning
--- | --- | --- | --- | ---
fold | boolean | `false` |  | Whether exact matching folds accents, case and punctuation.

## Placebo

Read-only measurements and graders have no intervention placebo; compare policies using the referee.

## When not to use it

Do not use whole-reply equality when explanations, synonyms or multiple valid names should count. Folding also discards punctuation that may carry meaning in code or mathematical answers.

## Implementation notes

1. Missing gold scores zero rather than matching a textual null (`graders/__init__.py`, `exact_match`).
2. Leading and trailing whitespace is ignored; internal differences remain unless fold=True (`graders/__init__.py`, `exact_match`, `normalize`).

## Reference

ours

## Our numbers

Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component.

No stored-policy replay exercising this component is published.

No built-in search benchmark records are published for this component.
