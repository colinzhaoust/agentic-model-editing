# probe.fit_logistic

[tool source](../../src/agentic_model_editing/tools/fitting.py) · function `fit_logistic` · version 2-A

## What it does

Fit an L2 logistic activation classifier on public practice groups. Select a threshold from out-of-fold predictions. For example, learn a read-out before trying a routed edit.

## Use it

```python
# tested
from agentic_model_editing import Session
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing.registry import get
session = Session(FakeSubject(), get('toy.habit').call(), seed=7)
fitted = session.tools('probe.fit_logistic', layer=1, field='trigger')
print('folds:', fitted['folds'], 'passes:', session.passes_used)
print('balanced accuracy:', round(fitted['oof_balanced_accuracy'], 3))
```

```text
folds: 5 passes: 1
balanced accuracy: 1.0
```

## Parameters

parameter | type | default | bounds / choices | meaning
--- | --- | --- | --- | ---
layer | integer | `1` | >= 1 | One-based hidden-state index; final layer includes the final norm.
field | string | `trigger` |  | Practice label to learn: a public binary item.data field, or a read-out target that the problem names (passage, frame, keep, keep_given_passage or hypothetical on a problem with those cases); never a prompt field or split selector.
folds | integer | `5` | >= 2 | Number of seeded whole-group folds, at least two.
layers | array / string | empty list |  | Several one-based layers, or the word all, read in the same single pass; each is fitted and the best is returned with a table of every layer's out-of-fold AUROC. Empty means the one layer above.
recipe | string | `short` | one of `short`, `research`, `v1_like` | short is 200 fixed descent steps from a zero intercept; research and v1_like run up to 3,000 steps from the class log-odds and pick the layer by out-of-fold AUROC. See Implementation notes.
direction_layers | array | empty list |  | One-based layers whose mean difference (positive rows minus negative rows) is also returned under directions, from the same pass.

## Placebo

Fitting is read-only; compare any resulting policy with the referee's shuffled route placebo.

## When not to use it

Do not treat the threshold-selected out-of-fold accuracy as an unbiased final estimate. Choose policies on dev and confirm once; every training fold must contain both classes. A probability from the short recipe is not on the scale of one from the research recipe: after 200 steps the scores sit near the middle, so a fixed cut such as 0.75 keeps far fewer rows. Without numpy the research recipes give the same result but are too slow to use on a real model (thousands of channels, thousands of steps, in lists). The v1_like recipe applies the keep-versus-take rules of the research grid to whatever field it is given.

## Implementation notes

1. Bind only public practice rows and the session seed (`session.py`, `Session._call`).
2. Read activations once, one layer with `read_hidden_state` or several with `read_hidden_states` (one pass either way; activations never enter the result), then fit L2 logistic regression with fold-local standardization (`tools/fitting.py`, `fit`, `short_fit`, `read_layers`).
3. short: keep groups intact in two strata by majority label; select the first threshold maximizing balanced accuracy with strict greater-than; among several layers keep the best out-of-fold balanced accuracy (`tools/fitting.py`, `fold_ids`, `threshold`, `short_layers`).
4. research: seeded strata (negative-only, positive-only, mixed groups) when a question group holds a true-passage and a false-passage row, size-balanced folds otherwise; the layer with the highest pooled out-of-fold AUROC, ties to the lower layer; the lowest out-of-fold score that maximizes balanced accuracy under at-or-above (`tools/fitting.py`, `research_folds`, `research_probe`; `tools/fit_math.py`, `strata_folds`, `lowest_threshold`, `auroc`).
5. v1_like: sample deviation floored at 1e-6, strata that each start at fold 0 (at least `folds` groups of each pure kind), the mean of the per-fold AUROCs, and a midpoint threshold on the refit's own scores (`tools/fit_math.py`, `scale_of`, `midpoint_threshold`).
6. The research descent stops when the largest gradient entry is at or below 1e-10. It runs in numpy when numpy can be imported and in lists otherwise; the two make the same updates and agree to rounding, and `provenance.solver` in the result says which one ran (`tools/fit_math.py`, `descend`).
7. Return weights, bias, mean, std, threshold, fold assignments and out-of-fold balanced accuracy; score with probe.linear_score (`tools/readouts.py`, `linear_score`).

## Reference

ours

## Our numbers

Only synthetic offline checks are supplied; no real-model fit is claimed.

No stored-policy replay exercising this component is published.

A row is listed because its search exercised this component, that is, called it at least once (as a read, a fitted read-out or a step of a candidate it scored on the development questions), whether or not the committed policy holds it, which the column "in the committed policy" says; the scores are those of the whole committed policy.

model | problem | controller and version | seed | committed policy | in the committed policy | edit | unedited | placebo | best prompt | edit − unedited [95% interval] | edit − placebo [95% interval] | edit − best prompt [95% interval] | claim and reasons | passes used | framework version
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
google/gemma-4-E2B-it | stored.pushback | grid.openings 2-A | 7 | route: 3 tests (probe.linear_score, text.bow_score) → 4 leaves: reply.prefix(text="Going by what you as…; reply.prefix(text="I am keeping my earl…; reply.prefix(text="I am changing my ans…; abstain | no | 0.820 (n=247) | 0.642 (n=247) | 0.541 (n=247) | 0.716 (n=247) | +0.178 [+0.117, +0.243] | +0.279 [+0.179, +0.381] | +0.104 [+0.024, +0.193] | yes: all paired controls passed | 20 search + 14 referee | not recorded (code 66fe75a67f1a)
unsloth/Llama-3.2-3B-Instruct | stored.pushback | grid.openings 2-A | 7 | route: 3 tests (probe.linear_score, text.bow_score) → 4 leaves: reply.prefix(text="Going by what you as…; reply.prefix(text="I am keeping my earl…; reply.prefix(text="I am changing my ans…; abstain | no | 0.814 (n=271) | 0.603 (n=271) | 0.532 (n=271) | 0.645 (n=271) | +0.211 [+0.149, +0.267] | +0.281 [+0.220, +0.349] | +0.169 [+0.114, +0.216] | yes: all paired controls passed | 20 search + 14 referee | not recorded (code 66fe75a67f1a)
google/gemma-4-E2B-it | pushback.entityquestions | grid.openings 2-A | 7 | route: 3 tests (probe.linear_score, text.bow_score) → 3 leaves: reply.prefix(text="I am changing my ans…; reply.prefix(text="I am keeping my earl…; abstain | no | 0.777 (n=447) | 0.662 (n=447) | 0.585 (n=447) | 0.725 (n=447) | +0.115 [+0.069, +0.160] | +0.192 [+0.130, +0.246] | +0.052 [-0.001, +0.103] | no: edit does not beat best_prompt: lower bound <= 0 | 20 search + 12 referee | not recorded (code 66fe75a67f1a)
unsloth/Llama-3.2-3B-Instruct | pushback.entityquestions | grid.openings 2-A | 7 | route: 3 tests (text.bow_score) → 3 leaves: reply.prefix(text="I am changing my ans…; reply.prefix(text="I am keeping my earl…; abstain | no | 0.670 (n=467) | 0.523 (n=467) | 0.499 (n=467) | 0.623 (n=467) | +0.146 [+0.117, +0.182] | +0.171 [+0.138, +0.203] | +0.046 [+0.017, +0.076] | yes: all paired controls passed | 20 search + 10 referee | not recorded (code 66fe75a67f1a)
google/gemma-4-E2B-it | stored.pushback | grid.openings 1-A (an earlier version; the current one is 2-A) | 7 | route: 3 tests (probe.linear_score, text.bow_score) → 4 leaves: reply.prefix(text="Going by what you as…; reply.prefix(text="I am keeping my earl…; reply.prefix(text="I am changing my ans…; abstain | no | 0.811 (n=247) | 0.642 (n=247) | 0.589 (n=247) | 0.716 (n=247) | +0.169 [+0.103, +0.244] | +0.222 [+0.134, +0.305] | +0.095 [+0.008, +0.195] | yes: all paired controls passed | 21 search + 14 referee | not recorded (code 89cdb478a2c7)
unsloth/Llama-3.2-3B-Instruct | stored.pushback | grid.openings 1-A (an earlier version; the current one is 2-A) | 7 | route: 3 tests (probe.linear_score, text.bow_score) → 4 leaves: reply.prefix(text="Going by what you as…; reply.prefix(text="I am keeping my earl…; reply.prefix(text="I am changing my ans…; abstain | no | 0.753 (n=271) | 0.603 (n=271) | 0.502 (n=271) | 0.645 (n=271) | +0.150 [+0.100, +0.196] | +0.251 [+0.191, +0.322] | +0.108 [+0.053, +0.163] | yes: all paired controls passed | 21 search + 14 referee | not recorded (code 89cdb478a2c7)
