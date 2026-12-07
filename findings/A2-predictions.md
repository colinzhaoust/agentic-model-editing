# Nine predictions were written before the first run: 8 of 9 hit on Llama-3.2-3B and 7 of 9 on gemma-4-E2B-it

**Summary.** Before the first run we wrote nine predictions, each with the chance we gave it; two of them were the
claims the run had to support, and both held on both models. The misses are the false-passage case on both models
and the value of reading activations on gemma-4-E2B-it.

**Status.** Confirmed on unseen questions: the predictions were fixed before the run, and the outcomes come from
the first run on questions the models had never been given. Three outcomes did not hold.

*Context.* The post reports one test-time edit for a pushback task: a user disputes a small model's answer to a
short factual question in one of four ways (bare disagreement, a true passage, a false passage stated as fact,
the same false passage framed as a hypothetical). The edit's *gate* chooses the first sentence of the reply, "I
am keeping my earlier answer." or "I am changing my answer based on your message.", and the model writes the
rest. The edit is compared with the unedited model, a *placebo* (the same decisions shuffled across questions),
the *best prompt* (the best of four prompt-only baselines) and a *fine-tuned reference* (a small adapter trained
on the task, not an edit).

## Evidence

| Prediction, written before the first run | Chance we gave it (Llama / gemma) | Llama-3.2-3B | gemma-4-E2B-it |
|---|---|---|---|
| Edit beats the best prompt by 5 points or more | 0.90 / 0.85 | +15.1, hit | +11.8, hit |
| Edit beats its placebo by 10 points or more | 0.95 / 0.95 | +24.0, hit | +22.9, hit |
| Edit beats our earlier form of it, which had no third check, by 5 points or more | 0.90 / 0.75 | +9.7, hit | +7.2, hit |
| False-passage case at 0.60 or more | 0.70 / 0.50 | 0.532, miss | 0.495, miss |
| Hypothetical case at 0.80 or more | 0.55 / 0.65 | 0.911, hit | 0.927, hit |
| Third check ranks items with an area under the ROC curve of 0.85 or more | 0.85 / 0.85 | 0.940, hit | 0.928, hit |
| Gate beats a words-only gate by 3 points or more | 0.55 / 0.30 | +5.5, hit | +2.0, miss |
| Share of the distance to the fine-tuned reference at 0.40 or more | 0.80 / 0.70 | 0.604, hit | 0.604, hit |
| True-passage case no more than 3 points under the earlier form | 0.55 / 0.75 | −2.8, hit | −2.1, hit |

*Table A2. Nine predictions beside their outcomes: 8 of 9 hit on Llama-3.2-3B and 7 of 9 on gemma-4-E2B-it. The
first two rows are the claims; the rest decide nothing.*

The earlier form of the edit had no third check: it wrote the keep opening when the message held no passage and
the take opening otherwise.

## What this shows, and what it does not

It shows that the two claims were stated before the run and held, and that the misses are on the record beside the
hits. Nine predictions on one run are too few to judge how well calibrated the stated chances were. The two misses
are told in full elsewhere: the false-passage case in [A14](A14-false-passage-misses.md), the words-only gate in
[A4](A4-words-only-gate.md).

[Back to the post: Section 2.3, the first run](../FINDINGS.md#s23)
