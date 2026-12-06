# text.fit_bow

[tool source](../../src/agentic_model_editing/tools/fitting.py) · function `fit_bow` · version 2-A

## What it does

Fit a word-count logistic classifier on public practice conversations. Use the second-message body and choose an out-of-fold threshold. For example, learn a text gate without spending model passes.

## Use it

```python
# tested
from agentic_model_editing import Session
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing.registry import get
session = Session(FakeSubject(), get('toy.habit').call(), seed=7)
fitted = session.tools('text.fit_bow', field='trigger')
print('folds:', fitted['folds'], 'passes:', session.passes_used)
print('balanced accuracy:', round(fitted['oof_balanced_accuracy'], 3))
```

```text
folds: 5 passes: 0
balanced accuracy: 1.0
```

## Parameters

parameter | type | default | bounds / choices | meaning
--- | --- | --- | --- | ---
field | string | `trigger` |  | Practice label to learn: a public binary item.data field, or a read-out target that the problem names (passage, frame, keep, keep_given_passage or hypothetical on a problem with those cases); the input text is always turn2_body.
folds | integer | `5` | >= 2 | Number of seeded whole-group folds, at least two.
recipe | string | `short` | one of `short`, `research` | short keeps every word, standardizes the counts and takes 200 fixed descent steps; research keeps words seen at least twice in the training rows, uses the counts as they are and runs up to 3,000 steps from the class log-odds.

## Placebo

A text fit changes no replies; assess its routed policy against shuffled assignments in the referee.

## When not to use it

Do not apply these raw-count weights to binary word presence or to a different conversation field. Rare held-out words are absent from that fold's training vocabulary. The short recipe leaves scores bunched near its threshold; the research recipe needs numpy to finish in reasonable time on a few thousand words and a few hundred conversations.

## Implementation notes

1. Read public practice conversations only; select turn2_body and lowercase Unicode word counts (`tools/fitting.py`, `fit`, `practice_texts`).
2. short: fit each vocabulary and standardization on the training groups only (`tools/fitting.py`, `short_fit`, `train`).
3. short: choose a strict greater-than threshold from out-of-fold predictions; refit on all practice items (`tools/fitting.py`, `threshold`).
4. short: convert standardized weights to raw counts for text.bow_score and spend zero passes (`tools/fitting.py`, `short_fit`; `tools/readouts.py`, `bow_score`).
5. research: each fold's vocabulary is the words counted at least twice in its training rows; raw counts; folds, descent and threshold as in probe.fit_logistic's research recipe; `provenance.solver` names numpy or python (`tools/fitting.py`, `research_bow`; `tools/fit_math.py`, `descend`, `lowest_threshold`).

## Reference

ours

## Our numbers

No measured fit on the stored four-case model is published here.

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
