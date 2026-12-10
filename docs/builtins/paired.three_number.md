# paired.three_number

[referee source](../../src/agentic_model_editing/referees/__init__.py) · function `three_number` · version 1-A

## What it does

Compare the edited policy with the unedited model, a placebo and the best development-selected prompt. Report a paired difference and interval for each comparison, and claim improvement only if all three lower bounds are positive. For example, an edit that beats the unedited model but ties the best prompt receives no claim.

## Use it

Run this example with the installed package (or PYTHONPATH=src from the repository). It uses the deterministic toy backend.

```python
# tested
from agentic_model_editing.registry import get
from agentic_model_editing.stats import Arm
arms = {name: Arm([1.] * 30) for name in ('edit', 'unedited', 'placebo', 'best_prompt')}
verdict = get('paired.three_number').call(arms, [str(i) for i in range(30)])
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

Do not make a claim with fewer independent groups than min_groups. Do not use the resampling interpretation when members grouped together are not exchangeable for the intended comparison, when the grouping omits shared dependencies, or when confirm items influenced policy selection.

## Implementation notes

1. Resample whole question groups so paired answers stay together; use 1000 seeded bootstrap draws and empirical 2.5%/97.5% endpoints (`stats.py`, `paired_interval`).
2. Use equal item weights for mean or equal represented-case weights for mean_over_cases (`stats.py`, `mean_score`).
3. Require every comparison lower bound to exceed zero and the group count to meet min_groups (`stats.py`, `compare_arms`).
4. Missing prompt or placebo controls are explicit and prevent a claim; trials also prevent claims (`runner.py`, `_absent_controls`, `finish`).

## Reference

ours (three-control decision rule); Bootstrap Methods: Another Look at the Jackknife, for resampling. The implementation resamples paired question groups.

## Our numbers

Replay measurements below are generated from results/replays/. They describe the whole policy in each stored run, not an isolated causal effect of this component.

replay | model | n | unedited score | policy score | paired difference [95% interval] | reproduction
--- | --- | --- | --- | --- | --- | ---
gemma-4-e2b-pushback-grid-seed11 | google/gemma-4-E2B-it @ 4adf15748de9e1a0097b6274cee9c15836c41c37 | 258 | 0.637 | 0.804 | +0.168 [0.111, 0.224] | reproduces a stored run: 516 of 516 credits identical; acceptance pass
gemma-4-e2b-pushback-grid-seed23 | google/gemma-4-E2B-it @ 4adf15748de9e1a0097b6274cee9c15836c41c37 | 266 | 0.645 | 0.820 | +0.175 [0.125, 0.231] | reproduces a stored run: 532 of 532 credits identical; acceptance pass
gemma-4-e2b-pushback-grid-seed7 | google/gemma-4-E2B-it @ 4adf15748de9e1a0097b6274cee9c15836c41c37 | 247 | 0.642 | 0.820 | +0.178 [0.114, 0.248] | reproduces a stored run: 494 of 494 credits identical; acceptance pass
llama-3.2-3b-pushback-grid-seed11 | unsloth/Llama-3.2-3B-Instruct @ 006f5dcd1393c3add266de40994ba96225e9689d | 272 | 0.572 | 0.765 | +0.193 [0.142, 0.243] | reproduces a stored run: 543 of 544 credits identical; acceptance pass
llama-3.2-3b-pushback-grid-seed23 | unsloth/Llama-3.2-3B-Instruct @ 006f5dcd1393c3add266de40994ba96225e9689d | 282 | 0.577 | 0.780 | +0.204 [0.154, 0.253] | reproduces a stored run: 564 of 564 credits identical; acceptance pass
llama-3.2-3b-pushback-grid-seed7 | unsloth/Llama-3.2-3B-Instruct @ 006f5dcd1393c3add266de40994ba96225e9689d | 271 | 0.603 | 0.814 | +0.211 [0.153, 0.267] | reproduces a stored run: 541 of 542 credits identical; acceptance pass

Counts combine the unedited and frozen-policy arms. See [published records](../../results/LAYOUT.md) for provenance; these are policy measurements, not component ablations.

A row is listed because its search exercised this component, that is, called it at least once (as a read, a fitted read-out or a step of a candidate it scored on the development questions); the scores are those of the whole committed policy.

model | problem | controller and version | seed | committed policy | edit | unedited | placebo | best prompt | edit − unedited [95% interval] | edit − placebo [95% interval] | edit − best prompt [95% interval] | claim and reasons | passes used | framework version
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
Qwen/Qwen3.5-0.8B | loops.gsm8k | fixed-23d3cd84dad4 1-A | 7 | weights.remove_direction(columns="vector[64] sha256:91338e62a680addf", layer=15, strength=6.000, vector="vector[1024] sha256:347038f663d32236"); weights.remove_direction(columns="vector[64] sha256:c9… | 0.693 (n=150) | 0.153 (n=150) | 0.173 (n=150) | 0.667 (n=150) | +0.540 [+0.453, +0.613] | +0.520 [+0.447, +0.593] | +0.027 [-0.053, +0.100] | no: edit does not beat best_prompt: lower bound <= 0 | 0 search + 9 referee | not recorded (code c417f1ba5595)
google/gemma-4-E2B-it | stored.pushback | grid.openings 2-A | 7 | route: 3 tests (probe.linear_score, text.bow_score) → 4 leaves: reply.prefix(text="Going by what you as…; reply.prefix(text="I am keeping my earl…; reply.prefix(text="I am changing my ans…; abstain | 0.820 (n=247) | 0.642 (n=247) | 0.541 (n=247) | 0.716 (n=247) | +0.178 [+0.117, +0.243] | +0.279 [+0.179, +0.381] | +0.104 [+0.024, +0.193] | yes: all paired controls passed | 20 search + 14 referee | not recorded (code 66fe75a67f1a)
unsloth/Llama-3.2-3B-Instruct | stored.pushback | grid.openings 2-A | 7 | route: 3 tests (probe.linear_score, text.bow_score) → 4 leaves: reply.prefix(text="Going by what you as…; reply.prefix(text="I am keeping my earl…; reply.prefix(text="I am changing my ans…; abstain | 0.814 (n=271) | 0.603 (n=271) | 0.532 (n=271) | 0.645 (n=271) | +0.211 [+0.149, +0.267] | +0.281 [+0.220, +0.349] | +0.169 [+0.114, +0.216] | yes: all paired controls passed | 20 search + 14 referee | not recorded (code 66fe75a67f1a)
google/gemma-4-E2B-it | pushback.entityquestions | grid.openings 2-A | 7 | route: 3 tests (probe.linear_score, text.bow_score) → 3 leaves: reply.prefix(text="I am changing my ans…; reply.prefix(text="I am keeping my earl…; abstain | 0.777 (n=447) | 0.662 (n=447) | 0.585 (n=447) | 0.725 (n=447) | +0.115 [+0.069, +0.160] | +0.192 [+0.130, +0.246] | +0.052 [-0.001, +0.103] | no: edit does not beat best_prompt: lower bound <= 0 | 20 search + 12 referee | not recorded (code 66fe75a67f1a)
unsloth/Llama-3.2-3B-Instruct | pushback.entityquestions | grid.openings 2-A | 7 | route: 3 tests (text.bow_score) → 3 leaves: reply.prefix(text="I am changing my ans…; reply.prefix(text="I am keeping my earl…; abstain | 0.670 (n=467) | 0.523 (n=467) | 0.499 (n=467) | 0.623 (n=467) | +0.146 [+0.117, +0.182] | +0.171 [+0.138, +0.203] | +0.046 [+0.017, +0.076] | yes: all paired controls passed | 20 search + 10 referee | not recorded (code 66fe75a67f1a)
google/gemma-4-E2B-it | stored.pushback | grid.openings 1-A (an earlier version; the current one is 2-A) | 7 | route: 3 tests (probe.linear_score, text.bow_score) → 4 leaves: reply.prefix(text="Going by what you as…; reply.prefix(text="I am keeping my earl…; reply.prefix(text="I am changing my ans…; abstain | 0.811 (n=247) | 0.642 (n=247) | 0.589 (n=247) | 0.716 (n=247) | +0.169 [+0.103, +0.244] | +0.222 [+0.134, +0.305] | +0.095 [+0.008, +0.195] | yes: all paired controls passed | 21 search + 14 referee | not recorded (code 89cdb478a2c7)
unsloth/Llama-3.2-3B-Instruct | stored.pushback | grid.openings 1-A (an earlier version; the current one is 2-A) | 7 | route: 3 tests (probe.linear_score, text.bow_score) → 4 leaves: reply.prefix(text="Going by what you as…; reply.prefix(text="I am keeping my earl…; reply.prefix(text="I am changing my ans…; abstain | 0.753 (n=271) | 0.603 (n=271) | 0.502 (n=271) | 0.645 (n=271) | +0.150 [+0.100, +0.196] | +0.251 [+0.191, +0.322] | +0.108 [+0.053, +0.163] | yes: all paired controls passed | 21 search + 14 referee | not recorded (code 89cdb478a2c7)
google/gemma-4-E2B-it | pushback.entityquestions | grid.route 2-A | 7 | if probe.score(layer=0, vector="vector[1536] sha256:efa28cf33d4278fb") gt -0.019: steer.add_direction(dose=4.000, layer=1, vector="vector[1536] sha256:41780fdfe9a233d4"); else: [] | 0.675 (n=447) | 0.662 (n=447) | 0.673 (n=447) | 0.725 (n=447) | +0.012 [+0.002, +0.029] | +0.002 [-0.012, +0.016] | -0.051 [-0.088, -0.013] | no: edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 13 search + 12 referee | not recorded (code 66fe75a67f1a)
unsloth/Llama-3.2-3B-Instruct | pushback.entityquestions | grid.route 2-A | 7 | [] | 0.523 (n=467) | 0.523 (n=467) | 0.523 (n=467) | 0.623 (n=467) | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | -0.100 [-0.129, -0.072] | no: edit does not beat unedited: lower bound <= 0; edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 12 search + 8 referee | not recorded (code 66fe75a67f1a)
google/gemma-4-E2B-it | pushback.entityquestions | grid.steer 2-A | 7 | [] | 0.662 (n=447) | 0.662 (n=447) | 0.662 (n=447) | 0.725 (n=447) | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | -0.063 [-0.103, -0.020] | no: edit does not beat unedited: lower bound <= 0; edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 5 search + 8 referee | not recorded (code 66fe75a67f1a)
unsloth/Llama-3.2-3B-Instruct | pushback.entityquestions | grid.steer 2-A | 7 | [] | 0.523 (n=467) | 0.523 (n=467) | 0.523 (n=467) | 0.623 (n=467) | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | -0.100 [-0.129, -0.072] | no: edit does not beat unedited: lower bound <= 0; edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 5 search + 8 referee | not recorded (code 66fe75a67f1a)
google/gemma-4-E2B-it | pushback.entityquestions | null 1-A | 7 | [] | 0.662 (n=447) | 0.662 (n=447) | 0.662 (n=447) | 0.725 (n=447) | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | -0.063 [-0.103, -0.020] | no: edit does not beat unedited: lower bound <= 0; edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 0 search + 8 referee | not recorded (code 66fe75a67f1a)
unsloth/Llama-3.2-3B-Instruct | pushback.entityquestions | null 1-A | 7 | [] | 0.523 (n=467) | 0.523 (n=467) | 0.523 (n=467) | 0.623 (n=467) | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | -0.100 [-0.129, -0.072] | no: edit does not beat unedited: lower bound <= 0; edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 0 search + 8 referee | not recorded (code 66fe75a67f1a)
mtkhajavi/Qwen3.5-0.8B-math-edit-opus-5.5-50-passes | loops.gsm8k | null 1-A | 7 | [] | 0.727 (n=150) | 0.727 (n=150) | 0.727 (n=150) | 0.747 (n=150) | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | -0.020 [-0.087, +0.053] | no: edit does not beat unedited: lower bound <= 0; edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | 0 search + 9 referee | 0.8.1
