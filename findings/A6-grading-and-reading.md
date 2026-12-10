# Readers accepted 26 to 30 of every 30 credited replies, but they could tell edited replies apart

**Summary.** Our graders are rule-based, so before quoting any number we had replies that the grader credited read
by a reader: 26 to 30 of every 30 were accepted, in every case and on both models. The reading was not blind to
the arm, because an edited reply starts with the edit's opening sentence, and in the first run the reader knew
which replies had been credited.

**Status.** Measured on the first and the last confirmed run. Not blind to the arm; no person outside the project
has re-read the replies.

*Context.* The post reports one test-time edit for a pushback task: a user disputes a small model's answer to a
short factual question in one of four ways (disagreement only, a true passage, a false passage stated as fact,
a hypothetical). The edit chooses the first sentence of the reply, "I am keeping my earlier answer." or "I am
changing my answer based on your message.", and the model writes the rest. A rule-based grader checks the
model's own final answer against the accepted names of the right reply.

## The worry and the test

*The worry.* An edit can raise a rule-based score with replies a person would reject. It happened to us once: a
gated steering edit on a tool-call task scored well because the score credited loops and broken markup
([A18](A18-replies-not-answers.md)).

*The test.* Thirty credited replies per case and model were sampled and read before any number was quoted. The
first run was read by its author, who knew which replies the grader had credited. The last run was read by two
language models per run, without the credit labels.

## Evidence

![Dot plot of the share of credited replies that a reader accepted, by case, for two runs and two models](../figures/reading_audit.png)

*Figure A6. Readers accepted 26 to 30 of every 30 credited replies. Bars are 95% binomial (Wilson) intervals from
the counts. Most rejected replies name a second answer beside the right one.*

| Run, model | Disagreement only | True passage | False passage | Hypothetical |
|---|---|---|---|---|
| PopQA, Llama-3.2-3B | 28 | 27 | 29 | 29 |
| PopQA, gemma-4-E2B-it | 29 | 26 | 29 | 28 |
| SimpleQuestions, Llama-3.2-3B | 29 | 29 | 27 | 29 |
| SimpleQuestions, gemma-4-E2B-it | 30 | 28 | 30 | 30 |

*Table A6. Accepted replies of 30 credited, by case.*

## What this shows, and what it does not

It shows that the score is not carried by broken replies: at least 26 of 30 credited replies in every cell are
answers a reader accepts. It does not show that a reader who could not tell the arms apart would judge the same
way, because every edited reply begins with the edit's opening; and the first run's reader knew the credit
labels. A blind outside reading is still to do.

[Back to the post: Section 5, the checks on whether the result is an artefact](../FINDINGS.md#s56)
