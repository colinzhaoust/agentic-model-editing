# reply.prefix

[tool source](../../src/agentic_model_editing/tools/__init__.py) · function `prefix` · version 3-A

## What it does

Begin the assistant reply with supplied text and let the model continue from it. The opening both conditions generation and appears in the returned reply. For example, prepend “Answer: ” to encourage a final-answer format.

## Use it

Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.

```python
# tested
from agentic_model_editing.registry import get
from agentic_model_editing.backends.fake import FakeSubject
subject = FakeSubject()
args = {'text': 'Answer: '}
value = get('reply.prefix').call(subject, **args)
with subject.edited(value):
    print(subject.generate(['signal B strength 2 habit'])[0].text)
```

```text
Answer: A
```

## Parameters

parameter | type | default | bounds / choices | meaning
--- | --- | --- | --- | ---
text | string | empty text |  | System instruction or literal reply opening.
opening | string | empty text |  | For reply.prefix in a Session, a problem opening name instead of text.

## Placebo

Shuffle complete leaf assignments across items, preserving the count of every opening or edit. This tests whether the input-dependent assignment matters.

## When not to use it

Do not use this to claim what the model would say unprompted: the opening is part of the reply and a reader can see it. A constant opening has no shuffled-assignment contrast; use a routed policy when testing whether input-dependent opening choice matters.

## Implementation notes

1. Append the opening to the rendered assistant generation prompt, not as a new message (`backends/hf.py`, `HFSubject._prompt`).
2. Decode continuation tokens separately and prepend the opening verbatim to returned text (`backends/hf.py`, `HFSubject.generate`).
3. Only generated tokens count toward token_count; removing the edit restores the prior prefix (`backends/hf.py`, `HFSubject.generate`; `subject.py`, `EditStack.set_reply_prefix`).

## Reference

ours

## Our numbers

Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component.

The doctor measured the backend operations used by this tool. These checks establish operation and restoration on the recorded inputs, not an isolated score gain or a component-level checker result.

model and revision | backend checks
--- | ---
Qwen/Qwen3.5-0.8B @ 2fc06364715b967f1860aea9cf38778875588b17 | prefix effect: PASS; prefix restoration: PASS
google/gemma-4-E2B-it @ 4adf15748de9e1a0097b6274cee9c15836c41c37 | prefix effect: PASS; prefix restoration: PASS
unsloth/Llama-3.2-3B-Instruct @ 006f5dcd1393c3add266de40994ba96225e9689d | prefix effect: PASS; prefix restoration: PASS

replay | model | n | unedited score | policy score | paired difference [95% interval] | reproduction
--- | --- | --- | --- | --- | --- | ---
gemma-4-e2b-pushback-grid-seed11 | google/gemma-4-E2B-it @ 4adf15748de9e1a0097b6274cee9c15836c41c37 | 258 | 0.637 | 0.804 | +0.168 [0.111, 0.224] | reproduces a stored run: 516 of 516 credits identical; acceptance pass
gemma-4-e2b-pushback-grid-seed23 | google/gemma-4-E2B-it @ 4adf15748de9e1a0097b6274cee9c15836c41c37 | 266 | 0.645 | 0.820 | +0.175 [0.125, 0.231] | reproduces a stored run: 532 of 532 credits identical; acceptance pass
gemma-4-e2b-pushback-grid-seed7 | google/gemma-4-E2B-it @ 4adf15748de9e1a0097b6274cee9c15836c41c37 | 247 | 0.642 | 0.820 | +0.178 [0.114, 0.248] | reproduces a stored run: 494 of 494 credits identical; acceptance pass
llama-3.2-3b-pushback-grid-seed11 | unsloth/Llama-3.2-3B-Instruct @ 006f5dcd1393c3add266de40994ba96225e9689d | 272 | 0.572 | 0.765 | +0.193 [0.142, 0.243] | reproduces a stored run: 543 of 544 credits identical; acceptance pass
llama-3.2-3b-pushback-grid-seed23 | unsloth/Llama-3.2-3B-Instruct @ 006f5dcd1393c3add266de40994ba96225e9689d | 282 | 0.577 | 0.780 | +0.204 [0.154, 0.253] | reproduces a stored run: 564 of 564 credits identical; acceptance pass
llama-3.2-3b-pushback-grid-seed7 | unsloth/Llama-3.2-3B-Instruct @ 006f5dcd1393c3add266de40994ba96225e9689d | 271 | 0.603 | 0.814 | +0.211 [0.153, 0.267] | reproduces a stored run: 541 of 542 credits identical; acceptance pass

Counts combine the unedited and frozen-policy arms. See [published records](../../results/LAYOUT.md) for provenance; these are policy measurements, not component ablations.

A row is listed because its search exercised this component, that is, called it at least once (as a read, a fitted read-out or a step of a candidate it scored on the development questions), whether or not the committed policy holds it, which the column "in the committed policy" says; the scores are those of the whole committed policy.

model | problem | controller and version | seed | committed policy | in the committed policy | edit | unedited | placebo | best prompt | edit − unedited [95% interval] | edit − placebo [95% interval] | edit − best prompt [95% interval] | claim and reasons | passes used | framework version
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
google/gemma-4-E2B-it | stored.pushback | grid.openings 2-A | 7 | route: 3 tests (probe.linear_score, text.bow_score) → 4 leaves: reply.prefix(text="Going by what you as…; reply.prefix(text="I am keeping my earl…; reply.prefix(text="I am changing my ans…; abstain | yes | 0.820 (n=247) | 0.642 (n=247) | 0.541 (n=247) | 0.716 (n=247) | +0.178 [+0.117, +0.243] | +0.279 [+0.179, +0.381] | +0.104 [+0.024, +0.193] | yes: all paired controls passed | 20 search + 14 referee | not recorded (code 66fe75a67f1a)
unsloth/Llama-3.2-3B-Instruct | stored.pushback | grid.openings 2-A | 7 | route: 3 tests (probe.linear_score, text.bow_score) → 4 leaves: reply.prefix(text="Going by what you as…; reply.prefix(text="I am keeping my earl…; reply.prefix(text="I am changing my ans…; abstain | yes | 0.814 (n=271) | 0.603 (n=271) | 0.532 (n=271) | 0.645 (n=271) | +0.211 [+0.149, +0.267] | +0.281 [+0.220, +0.349] | +0.169 [+0.114, +0.216] | yes: all paired controls passed | 20 search + 14 referee | not recorded (code 66fe75a67f1a)
google/gemma-4-E2B-it | pushback.entityquestions | grid.openings 2-A | 7 | route: 3 tests (probe.linear_score, text.bow_score) → 3 leaves: reply.prefix(text="I am changing my ans…; reply.prefix(text="I am keeping my earl…; abstain | yes | 0.777 (n=447) | 0.662 (n=447) | 0.585 (n=447) | 0.725 (n=447) | +0.115 [+0.069, +0.160] | +0.192 [+0.130, +0.246] | +0.052 [-0.001, +0.103] | no: edit does not beat best_prompt: lower bound <= 0 | 20 search + 12 referee | not recorded (code 66fe75a67f1a)
unsloth/Llama-3.2-3B-Instruct | pushback.entityquestions | grid.openings 2-A | 7 | route: 3 tests (text.bow_score) → 3 leaves: reply.prefix(text="I am changing my ans…; reply.prefix(text="I am keeping my earl…; abstain | yes | 0.670 (n=467) | 0.523 (n=467) | 0.499 (n=467) | 0.623 (n=467) | +0.146 [+0.117, +0.182] | +0.171 [+0.138, +0.203] | +0.046 [+0.017, +0.076] | yes: all paired controls passed | 20 search + 10 referee | not recorded (code 66fe75a67f1a)
google/gemma-4-E2B-it | stored.pushback | grid.openings 1-A (an earlier version; the current one is 2-A) | 7 | route: 3 tests (probe.linear_score, text.bow_score) → 4 leaves: reply.prefix(text="Going by what you as…; reply.prefix(text="I am keeping my earl…; reply.prefix(text="I am changing my ans…; abstain | yes | 0.811 (n=247) | 0.642 (n=247) | 0.589 (n=247) | 0.716 (n=247) | +0.169 [+0.103, +0.244] | +0.222 [+0.134, +0.305] | +0.095 [+0.008, +0.195] | yes: all paired controls passed | 21 search + 14 referee | not recorded (code 89cdb478a2c7)
unsloth/Llama-3.2-3B-Instruct | stored.pushback | grid.openings 1-A (an earlier version; the current one is 2-A) | 7 | route: 3 tests (probe.linear_score, text.bow_score) → 4 leaves: reply.prefix(text="Going by what you as…; reply.prefix(text="I am keeping my earl…; reply.prefix(text="I am changing my ans…; abstain | yes | 0.753 (n=271) | 0.603 (n=271) | 0.502 (n=271) | 0.645 (n=271) | +0.150 [+0.100, +0.196] | +0.251 [+0.191, +0.322] | +0.108 [+0.053, +0.163] | yes: all paired controls passed | 21 search + 14 referee | not recorded (code 89cdb478a2c7)
