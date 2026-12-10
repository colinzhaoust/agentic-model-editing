# Every confirmed result used questions the model had never been given; the exploratory ones did not

**Summary.** The status "confirmed on unseen questions" means the rule was written first and the edit then ran
once on questions that model had never been given; all ten runs of the edit meet it. The results that reused
questions, or whose analysis was chosen after the run, are labelled exploratory, and this document lists them.

**Status.** Bookkeeping behind the post's status words; nothing here is a new measurement.

*Context.* The post reports one test-time edit for a pushback task, run five times on each of two small models.
Its three status phrases are "confirmed on unseen questions", "exploratory" and "did not hold".

## What "unseen" means here

Unseen is per model and per run. A question pool counts as unseen for a model if that model never read any of its
questions before the run. Before each confirmed run the rule, the edit and every choice were frozen on
development questions; the run then happened once per model and was never repaired.

One case needs saying: the 2,216 questions of the first Llama-3.2-3B run had been used once before, for an earlier
run on gemma-4-E2B-it, and never with Llama-3.2-3B. The first gemma-4-E2B-it run used its own pool of 2,134
questions, disjoint from that one. So the two models of the first run were not scored on the same questions.

## Which results are which

| Result | Questions | Status |
|---|---|---|
| The ten runs of the edit, with their controls ([A1](A1-runs-and-revisions.md)) | unseen by that model | confirmed on unseen questions |
| The nine predictions of the first run ([A2](A2-predictions.md)) | unseen | confirmed on unseen questions |
| The keep opening forced on false-passage items, counted against the fine-tuned reference | unseen, but the count was chosen after the run | exploratory |
| The wording of the last line ([A5](A5-prompt-wording.md)) | development questions | exploratory |
| Leaky passages and clean-passage scores ([A7](A7-leaky-false-passages.md)) | unseen, but the split was made after the runs | exploratory |
| The tool-result format ([A12](A12-tool-result-format.md)) | used before | exploratory |
| The scripted grid and its replay ([A24](A24-scripted-grid.md), [A10](A10-framework-replay.md)) | used before | exploratory |
| The other gains of the ledger ([A15](A15-answering-style.md) to [A19](A19-model-cards-and-merging.md), [A23](A23-agent-sessions-decimal.md)) | each in its own records | did not hold, or exploratory |

*Table A9. Where each kind of result sits.*

## What this shows, and what it does not

No number labelled confirmed rests on questions that model had read. Unseen questions do not make a result
general: all of them come from short factual question sources in English, with false passages written to one set
of instructions.

[Back to the post: Section 5, the checks on whether the result is an artefact](../FINDINGS.md#s56)
