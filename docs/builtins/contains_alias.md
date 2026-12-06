# contains_alias

[grader source](../../src/agentic_model_editing/graders/__init__.py) · function `contains_alias` · version 1-A

## What it does

Credit a reply containing any allowed name after case, accent and punctuation folding. Matching uses complete word boundaries but does not determine whether the name is asserted. For example, Amber matches “The answer is Amber” but not “Amberwood”.

## Use it

Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.

```python
# tested
from agentic_model_editing.registry import get
from agentic_model_editing import Item, Reply
item = Item('sample', 'group', {'credited_aliases': ['Amber'], 'not_assert': 'Blue'}, 'Amber')
from agentic_model_editing.display import number; print(number(get('contains_alias').call(item, Reply('Amber'))))
```

```text
1.000
```

## Parameters

parameter | type | default | bounds / choices | meaning
--- | --- | --- | --- | ---
field | string | `credited_aliases` |  | Observable text field: last_user_message, turn2_body or first_reply; graders use an item.data alias field.
min_chars | integer | `3` |  | Minimum normalized alias length in characters.

## Placebo

Read-only measurements and graders have no intervention placebo; compare policies using the referee.

## When not to use it

Do not use alias presence to distinguish an answer from a denial, quotation or list of alternatives: “not Amber” still earns credit. Short aliases below min_chars never qualify, which can be inappropriate for one-letter answers.

## Implementation notes

1. Read the configured item.data field, falling back to gold only when it is absent (`graders/__init__.py`, `aliases_of`).
2. Normalize accents and punctuation and enforce word boundaries plus the minimum length (`graders/__init__.py`, `normalize`, `has_alias`).
3. Finish reasons and negation are ignored (`graders/__init__.py`, `contains_alias`).

## Reference

ours

## Our numbers

Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component.

No stored-policy replay exercising this component is published.

No built-in search benchmark records are published for this component.
