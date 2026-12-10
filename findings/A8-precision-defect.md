# A self-check left Llama-3.2-3B in a perturbed state: about 2% of replies change, and paired differences stand

**Summary.** A self-check that ran before the arms cast the model to another precision and back, and left one
table in lower precision; in the first Llama-3.2-3B run, 55 to 64 of 3,429 replies per arm differ from what the
model gives as loaded, and the edit's score moves from 0.785 to 0.7863. Every arm of a run except the fine-tuned reference, which was loaded separately, shared the state, so the
comparisons among those arms stand; the absolute numbers are those of a slightly perturbed model.

**Status.** A correction, found and measured on 2026-12-02 on the first Llama-3.2-3B run; inferred for the later
runs.

*Context.* The post reports one test-time edit for a pushback task, run on Llama-3.2-3B and gemma-4-E2B-it. Each
run scores several *arms* on the same questions: the unedited model, a placebo, the best prompt, the edit, and a
fine-tuned reference.

## What happened

*The defect.* A self-check that ran before the arms cast the model to another precision and back. It left the
table of rotary position frequencies in lower precision, so about 2% of replies change. Every arm of a run shared
the state, except the fine-tuned reference.

*How it was found.* Rewritten code had to reproduce old replies exactly, and did not.

## Evidence

![Bar chart of replies that differ from the stored run with the model as loaded and after the precision round trip](../figures/round_trip.png)

*Figure A8. Between 55 and 64 of 3,429 replies per arm differ from the stored first run on Llama-3.2-3B when the
model is used as loaded, and 0 differ when the precision round trip is repeated. The counts are exact, from a
deterministic rerun, so there is no interval.*

| Arm | Replies that differ, model as loaded | Replies that differ, round trip repeated |
|---|---|---|
| Unedited | 55 of 3,429 | 0 |
| Keep opening on every item | 64 of 3,429 | 0 |
| Take opening on every item | 56 of 3,429 | 0 |

*Table A8. The rerun reproduces the stored replies exactly only when the defect is reproduced too. The edit's
four-case score is 0.785 as stored and 0.7863 on the model as loaded.*

## What this shows, and what it does not

The paired differences between arms are safe, because the arms shared the state. Absolute scores of the
Llama-3.2-3B runs are those of the perturbed model. The fine-tuned reference did not share the state, so the
distance to it carries this small offset. We tested this on the first Llama-3.2-3B run only; for the later runs it
is inferred from recorded settings or from the code path. gemma-4-E2B-it never ran the self-check.

[Back to the post: Section 5, the checks on whether the result is an artefact](../FINDINGS.md#s56) · [Section 6, limitations](../FINDINGS.md#s6)
