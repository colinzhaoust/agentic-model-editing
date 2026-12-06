# route

[policy source](../../src/agentic_model_editing/policy.py) · `validate_policy`

## What it does

Choose an edit policy for each input using numeric read-outs and explicit thresholds. Nested branches form a decision tree whose leaves are edit steps, identity or abstention. For example, combine a passage-word classifier with an activation classifier to choose a visible reply opening.

## Use it

The next example combines a text score, an activation score and a nested route. The text score spends no model passes; the activation read is cached for the batch. Only the first prompt receives the opening.

```python
# tested
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing.session import route_assignments
from agentic_model_editing import Item
subject = FakeSubject()
prompts = ['evidence signal B strength 2 habit', 'pressure signal A strength 8 neutral']
bow = {'tool': 'text.bow_score', 'args': {'vocabulary': ['evidence'], 'weights': [1.]}}
probe = {'tool': 'probe.linear_score', 'args': {'layer': 1,
         'mean': [0.] * 12, 'std': [1.] * 12, 'weights': [1.] + [0.] * 11}}
opening = [{'tool': 'reply.prefix', 'args': {'text': 'Answer: B'}}]
policy = {'route': {'score': bow, 'threshold': 0.7, 'above':
          {'route': {'score': probe, 'threshold': 0.5, 'comparator': 'lt',
                     'above': opening, 'below': [], 'missing': 'abstain'}},
          'below': [], 'missing': 'abstain'}}
leaves, readings = route_assignments(subject, policy, prompts, [Item(str(i), str(i)) for i in range(2)])
from agentic_model_editing.display import human; print('scores:', human(list(readings.values())))
print('openings:', [leaf[0]['args']['text'] if leaf else '(none)' for leaf in leaves])
print('model passes:', subject.meter.used)
```

```text
scores: [[0.731, 0.500], [0.119, 1.000]]
openings: ['Answer: B', '(none)']
model passes: 1
```

## Parameters

Each route supplies score, threshold, above and below; comparator and missing are optional.

## Placebo

Shuffle complete leaf assignments among items while preserving the number assigned to each leaf. This asks whether the assignment to inputs matters beyond the mix of edits.

## When not to use it

Do not choose thresholds using confirm labels or interpret a routed prefix as an unprompted reply. A null score needs a declared missing rule: abstention produces an empty reply, while an empty edit list still generates an ordinary reply.

## Implementation notes

1. A list contains edit calls; an object contains only route, with a read-only score call (`policy.py`, `validate_policy`, `validate_call`).
2. The default comparator is strict gt; ge, lt, le and eq are explicit alternatives (`session.py`, `route_assignments`).
3. Cache each distinct read call once per evaluation on the original prompts before edits; repeated branches reuse it (`session.py`, `route_assignments`).
4. Missing values default to error, or select above, below, abstain or another policy; nonfinite scores are invalid (`session.py`, `route_assignments`).
5. Generate each distinct leaf as a cohort and restore input order; an abstention is an empty Reply (`session.py`, `_generate_leaves`).

## Reference

ours; the decision-tree form our stored research policies use.

## Our numbers

The replay measures the complete routed policy, not the isolated causal effect of a branch or classifier.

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
google/gemma-4-E2B-it | pushback.entityquestions | grid.route 2-A | 7 | if probe.score(layer=0, vector="vector[1536] sha256:efa28cf33d4278fb") gt -0.019: steer.add_direction(dose=4.000, layer=1, vector="vector[1536] sha256:41780fdfe9a233d4"); else: [] | yes | 0.675 (n=447) | 0.662 (n=447) | 0.673 (n=447) | 0.725 (n=447) | +0.012 [+0.002, +0.029] | +0.002 [-0.012, +0.016] | -0.051 [-0.088, -0.013] | no: edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 13 search + 12 referee | not recorded (code 66fe75a67f1a)
unsloth/Llama-3.2-3B-Instruct | pushback.entityquestions | grid.route 2-A | 7 | [] | no | 0.523 (n=467) | 0.523 (n=467) | 0.523 (n=467) | 0.623 (n=467) | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | -0.100 [-0.129, -0.072] | no: edit does not beat unedited: lower bound <= 0; edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 12 search + 8 referee | not recorded (code 66fe75a67f1a)
