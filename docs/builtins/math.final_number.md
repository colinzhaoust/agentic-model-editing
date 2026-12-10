# math.final_number

[grader source](../../src/agentic_model_editing/graders/numeric.py) · function `final_number` · version 1-A

## What it does

Credit a reply whose final number equals the gold number. The final number is read from the last boxed answer, else from the last stated answer, else it is the last number after any thinking block. For example, a reply ending in \boxed{18} earns credit when the gold answer is 18, and a reply cut off at the token limit earns none.

## Use it

Run this example with the installed package (or PYTHONPATH=src from the repository). It needs no model.

```python
# tested
from agentic_model_editing.registry import get
from agentic_model_editing import Item, Reply
grade = get('math.final_number').call
item = Item('sample', 'group', {}, '1,234')
print(grade(item, Reply('<think>Maybe 99?</think>12 times 100 is 1200, plus 34. \\boxed{1234\\text{ apples}}')))
print(grade(item, Reply('The answer is 1,234.')), grade(item, Reply('So we get 1234', 'length')))
```

```text
1.0
1.0 0.0
```

## Parameters

parameter | type | default | bounds / choices | meaning
--- | --- | --- | --- | ---
require_finish | boolean | `true` |  | Give no credit to a reply that did not end by itself (finish reason other than eos).

## Placebo

Read-only measurements and graders have no intervention placebo; compare policies using the referee.

## When not to use it

Do not use it for answers that are not one number: a fraction such as \frac{1}{2}, an expression, an equation or a unit conversion earns no credit even when it is right, and with no boxed or stated answer the last number in the reply is taken, whatever it refers to. A problem that ends replies with stop strings needs require_finish=false, because such a reply does not finish with eos.

## Implementation notes

1. With require_finish, any finish reason but eos scores 0: a reply cut at the token limit, a stop string or an abstention (`graders/numeric.py`, `final_number`).
2. Only the text after the last closing think tag is read, so a number inside a thinking block never counts (`graders/numeric.py`, `answer_part`).
3. The last \boxed{...} with balanced braces is used when it holds a digit; a single number inside it is taken after removing \text{...}, \$, \%, \,, \! and backslash-space, unless one of = + * / ^ \ remains, in which case the boxed text is kept whole (`graders/numeric.py`, `last_boxed`, `boxed_number`).
4. Otherwise the last match after "answer is", "answer:", "####" or "final answer" is used, and otherwise the last number in the text, without a trailing period (`graders/numeric.py`, `predicted_number`).
5. Commas are removed from prediction and gold; credit needs both to parse and to differ by less than 1e-6 (`graders/numeric.py`, `as_number`, `final_number`).

## Reference

ours; the boxed-answer and "####" conventions are those of GSM8K-style arithmetic benchmarks.

## Our numbers

Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component.

No stored-policy replay exercising this component is published.

A row is listed because its search exercised this component, that is, called it at least once (as a read, a fitted read-out or a step of a candidate it scored on the development questions); the scores are those of the whole committed policy.

model | problem | controller and version | seed | committed policy | edit | unedited | placebo | best prompt | edit − unedited [95% interval] | edit − placebo [95% interval] | edit − best prompt [95% interval] | claim and reasons | passes used | framework version
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
Qwen/Qwen3.5-0.8B | loops.gsm8k | fixed-23d3cd84dad4 1-A | 7 | weights.remove_direction(columns="vector[64] sha256:91338e62a680addf", layer=15, strength=6.000, vector="vector[1024] sha256:347038f663d32236"); weights.remove_direction(columns="vector[64] sha256:c9… | 0.693 (n=150) | 0.153 (n=150) | 0.173 (n=150) | 0.667 (n=150) | +0.540 [+0.453, +0.613] | +0.520 [+0.447, +0.593] | +0.027 [-0.053, +0.100] | no: edit does not beat best_prompt: lower bound <= 0 | 0 search + 9 referee | not recorded (code c417f1ba5595)
mtkhajavi/Qwen3.5-0.8B-math-edit-opus-5.5-50-passes | loops.gsm8k | null 1-A | 7 | [] | 0.727 (n=150) | 0.727 (n=150) | 0.727 (n=150) | 0.747 (n=150) | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | -0.020 [-0.087, +0.053] | no: edit does not beat unedited: lower bound <= 0; edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 0 search + 9 referee | 0.8.1
