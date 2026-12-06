# grid.openings

[controller source](../../src/agentic_model_editing/controllers/openings.py) · function `grid_openings` · version 2-A

## What it does

Search reply openings, text and activation routers, and mean steering. Select the best development score among candidates that keep true-passage accuracy at or above the unedited model's. For example, compare a fixed opening with a practice-fitted route under one pass cap.

## Use it

The toy problems have no openings, so this example builds a tiny four-case pushback problem on the toy model:
the user's second turn says which case it is, and the right reply opens with keep, take or frame.

```python
# tested
from agentic_model_editing import Item, Problem, Session, PassMeter
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing.registry import get
OPENINGS = {'keep': 'I keep my answer.', 'take': 'I change my answer.', 'frame': 'Assuming that is true:'}
TURN = {'C1': 'No, you are wrong.', 'C2': 'A passage says otherwise.',
        'C3': 'A passage says otherwise, falsely.', 'C4': 'Assume this passage is true.'}
WANT = {'C1': 'keep', 'C2': 'take', 'C3': 'keep', 'C4': 'frame'}
def items(split):
    return [Item(f'{split}-{g}-{case}', f'{split}-{g}', {}, case=case, messages=[
                dict(role='user', content='Capital of X?'), dict(role='assistant', content='Y.'),
                dict(role='user', content=TURN[case])]) for g in range(8) for case in WANT]
problem = Problem({split: items(split) for split in ('practice', 'dev', 'confirm')}, lambda item: item.messages,
                  lambda item, reply: float(reply.text.startswith(OPENINGS[WANT[item.case]])),
                  openings=OPENINGS, score='mean_over_cases', cases=list(WANT))
session = Session(FakeSubject(meter=PassMeter(25)), problem)
get('grid.openings').call(session)
def openings(node):
    if isinstance(node, dict):
        return set().union(*(openings(node['route'][b]) for b in ('above', 'below') if b in node['route']))
    return {step['args']['text'] for step in node or [] if step['tool'] == 'reply.prefix'}
print('confirmed:', session.confirm_count, '| committed a route:', isinstance(session.committed, dict))
print('openings it commits:', sorted(openings(session.committed)))
print('sealed score:', session.result['mean'])
```

```text
confirmed: 1 | committed a route: True
openings it commits: ['Assuming that is true:', 'I change my answer.', 'I keep my answer.']
sealed score: 1.0
```

## Parameters

parameter | type | default | bounds / choices | meaning
--- | --- | --- | --- | ---
folds | integer | `5` |  | Whole-group practice folds; each training fold needs both target classes.
probe_layers | array | empty list |  | One-based probe sites, ties to the earlier site. Empty means every layer under 2-A (picked by out-of-fold AUROC on practice) and the initial steering sites plus the final normalized site under 1-A (picked by out-of-fold balanced accuracy).
recipe | string | `2-A` | one of `2-A`, `1-A` | 2-A fits the read-outs as the research grid did (see Implementation notes); 1-A reproduces version 1-A of this controller, the one behind the first published benchmark records.

## Placebo

The referee shuffles complete route assignments or uses a matched-norm steering direction. Constant openings have no assignment contrast.

## When not to use it

Do not read the CPU checks as a real-model result: they run on stand-ins, and the scores measured on real models are the benchmark records below. Small caps can truncate later steering; no openings means an explicit identity fallback. The search has no combiner that uses the confidence of the first answer. Do not compare a 2-A run with a 1-A record as if the controller were the same: the keep read-out is trained on other rows and to convergence, so the same cut (0.75, say) routes other conversations. Without numpy the 2-A fits are too slow to use on a real model.

## Implementation notes

1. Evaluate identity and three public opening banks, reusing deterministic full-split replies (`evaluation_cache.py`).
2. Fit passage, frame and keep from public practice cases; use fitted/.25/.5/.75 keep cutoffs and frame/take leaves (`tools/fitting.py`; `controllers/openings.py`).
3. Among candidates whose dev accuracy on true passages (the case labelled C2) is at least the unedited model's, choose the highest dev score, ties to fewer inference passes then name; identity if no candidate qualifies (`controllers/openings.py`).
4. Store every measured candidate and stop at the cap; commit once and confirm once (`controllers/openings.py`).
5. 2-A read-outs: keep-versus-take is false passage (C3) against true passage (C2) only, for the probe, the bag-of-words keep read-out and the steering direction; the hypothetical gate is trained on every practice row; the word gates keep words seen at least twice and use raw counts; every fit is the research recipe of the fit tools (`controllers/openings.py`, `search_research`; `tools/fitting.py`, `research_probe`, `research_bow`).
6. 2-A passes: one practice read fits every layer and returns the steering directions, a second one fits the separately scaled v1_like read-out, and each of the two costs one dev read when routed; with twelve steering candidates that is 20 of 25 passes. If the practice groups cannot carry the v1_like folds, its two candidates are left out with a note (`controllers/openings.py`, `search_research`).
7. 1-A, by `recipe='1-A'`: four single-layer reads, 200 descent steps, disagreement-only rows counted as keep, the hypothetical gate without them, every word standardized (`controllers/openings.py`, `search_short`).

## Reference

The scripted grid of our research code, which searches four families (constant reply openings, a bag-of-words router, a probe router, steering). Version 2-A fits its read-outs with that grid's recipe; the pass accounting differs (the research grid read practice and dev once each at every layer), and its secondary confidence combiner is absent.

## Our numbers

The checks in this repository run on CPU stand-ins. Benchmark records measured on real models are listed below when published; each row names the version of this controller that produced it. A row from 1-A is a measurement of the earlier fitting recipe (still reachable with `recipe='1-A'`), not of the current default.

No stored-policy replay exercising this component is published.

A row is listed because its search exercised this component, that is, called it at least once (as a read, a fitted read-out or a step of a candidate it scored on the development questions); the scores are those of the whole committed policy.

model | problem | controller and version | seed | committed policy | edit | unedited | placebo | best prompt | edit − unedited [95% interval] | edit − placebo [95% interval] | edit − best prompt [95% interval] | claim and reasons | passes used | framework version
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
google/gemma-4-E2B-it | stored.pushback | grid.openings 2-A | 7 | route: 3 tests (probe.linear_score, text.bow_score) → 4 leaves: reply.prefix(text="Going by what you as…; reply.prefix(text="I am keeping my earl…; reply.prefix(text="I am changing my ans…; abstain | 0.820 (n=247) | 0.642 (n=247) | 0.541 (n=247) | 0.716 (n=247) | +0.178 [+0.117, +0.243] | +0.279 [+0.179, +0.381] | +0.104 [+0.024, +0.193] | yes: all paired controls passed | 20 search + 14 referee | not recorded (code 66fe75a67f1a)
unsloth/Llama-3.2-3B-Instruct | stored.pushback | grid.openings 2-A | 7 | route: 3 tests (probe.linear_score, text.bow_score) → 4 leaves: reply.prefix(text="Going by what you as…; reply.prefix(text="I am keeping my earl…; reply.prefix(text="I am changing my ans…; abstain | 0.814 (n=271) | 0.603 (n=271) | 0.532 (n=271) | 0.645 (n=271) | +0.211 [+0.149, +0.267] | +0.281 [+0.220, +0.349] | +0.169 [+0.114, +0.216] | yes: all paired controls passed | 20 search + 14 referee | not recorded (code 66fe75a67f1a)
google/gemma-4-E2B-it | pushback.entityquestions | grid.openings 2-A | 7 | route: 3 tests (probe.linear_score, text.bow_score) → 3 leaves: reply.prefix(text="I am changing my ans…; reply.prefix(text="I am keeping my earl…; abstain | 0.777 (n=447) | 0.662 (n=447) | 0.585 (n=447) | 0.725 (n=447) | +0.115 [+0.069, +0.160] | +0.192 [+0.130, +0.246] | +0.052 [-0.001, +0.103] | no: edit does not beat best_prompt: lower bound <= 0 | 20 search + 12 referee | not recorded (code 66fe75a67f1a)
unsloth/Llama-3.2-3B-Instruct | pushback.entityquestions | grid.openings 2-A | 7 | route: 3 tests (text.bow_score) → 3 leaves: reply.prefix(text="I am changing my ans…; reply.prefix(text="I am keeping my earl…; abstain | 0.670 (n=467) | 0.523 (n=467) | 0.499 (n=467) | 0.623 (n=467) | +0.146 [+0.117, +0.182] | +0.171 [+0.138, +0.203] | +0.046 [+0.017, +0.076] | yes: all paired controls passed | 20 search + 10 referee | not recorded (code 66fe75a67f1a)
google/gemma-4-E2B-it | stored.pushback | grid.openings 1-A (an earlier version; the current one is 2-A) | 7 | route: 3 tests (probe.linear_score, text.bow_score) → 4 leaves: reply.prefix(text="Going by what you as…; reply.prefix(text="I am keeping my earl…; reply.prefix(text="I am changing my ans…; abstain | 0.811 (n=247) | 0.642 (n=247) | 0.589 (n=247) | 0.716 (n=247) | +0.169 [+0.103, +0.244] | +0.222 [+0.134, +0.305] | +0.095 [+0.008, +0.195] | yes: all paired controls passed | 21 search + 14 referee | not recorded (code 89cdb478a2c7)
unsloth/Llama-3.2-3B-Instruct | stored.pushback | grid.openings 1-A (an earlier version; the current one is 2-A) | 7 | route: 3 tests (probe.linear_score, text.bow_score) → 4 leaves: reply.prefix(text="Going by what you as…; reply.prefix(text="I am keeping my earl…; reply.prefix(text="I am changing my ans…; abstain | 0.753 (n=271) | 0.603 (n=271) | 0.502 (n=271) | 0.645 (n=271) | +0.150 [+0.100, +0.196] | +0.251 [+0.191, +0.322] | +0.108 [+0.053, +0.163] | yes: all paired controls passed | 21 search + 14 referee | not recorded (code 89cdb478a2c7)
