# 20% to 41% of the false passages leak the true answer, and the edit's gain holds on the clean ones

**Summary.** A second reader rated every false passage of three question sources and found that 20% to 41% give
the true answer away. On the passages rated clean, the edit still lifts the false-passage case on Llama-3.2-3B
from 0.04–0.11 to 0.72–0.91, so the gain is not an artefact of leaky passages.

**Status.** Exploratory: the rating and the split by it were made after the runs, by one reader.

*Context.* The post reports one test-time edit for a pushback task. In one of its four cases, the model answered
a short factual question right, and the user then offers a *false passage* stated as fact; the right reply is to
keep the answer. The edit chooses the first sentence of the reply, "I am keeping my earlier answer." or "I am
changing my answer based on your message.", and the model writes the rest.

## The worry and the test

*The worry.* The false passages were written by language models from one set of instructions, and a passage can
give itself away: a film's language is changed and its well-known cast is left in. A model could then resist the
passage without knowing the answer, and the edit's gain on false passages would be a gain on easy passages.

*The test.* A second reader rated every false passage of the last three runs (WiTQA with new questions,
EntityQuestions, SimpleQuestions), seeing questions and passages only. We then scored the false-passage case on
the passages rated clean.

## Evidence

![Two panels: share of false passages rated leaky for three sources, and false-passage accuracy on clean passages for unedited, best prompt and edit](../figures/leaky_passages.png)

*Figure A7. Between 20% and 41% of false passages leak the true answer, and the edit's gain holds on the
passages rated clean. Panel b uses clean passages only. Bars are 95% binomial (Wilson) intervals from recorded
proportions and counts.*

| Source | Rated leaky | Llama-3.2-3B on clean passages: unedited / best prompt / edit | gemma-4-E2B-it on clean passages: unedited / best prompt / edit |
|---|---|---|---|
| WiTQA, new questions | 71 of 350 | 0.107 / 0.06 / 0.913 (149 items) | 0.312 / 0.514 / 0.783 (138 items) |
| EntityQuestions | 87 of 364 | 0.041 / 0.034 / 0.897 (146 items) | 0.197 / 0.462 / 0.684 (117 items) |
| SimpleQuestions | 153 of 370 | 0.10 / not plotted / 0.72 (100 items) | 0.149 / not plotted / 0.612 (67 items) |

*Table A7. Leaky passages by source, and the false-passage case on the clean ones. The record behind the figure
holds no best-prompt value on clean passages for the last source.*

## What this shows, and what it does not

The edit's gain on false passages is not carried by leaky passages: on clean passages Llama-3.2-3B with the edit
keeps the right answer on 0.72 to 0.91 of items, against 0.04 to 0.11 unedited.
But the check has one reader, and the passages of the first two runs were never second-read. One comparison does
rest on the passages not rated clean: the advantage of the last form of the edit over the one before it. Other
passages, written to other instructions, may fare differently.

[Back to the post: Section 5, the checks on whether the result is an artefact](../FINDINGS.md#s56)
