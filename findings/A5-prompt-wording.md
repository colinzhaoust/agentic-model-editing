# The last line of the user's turn moves unedited accuracy by 14 to 28 points, and restating the question halves the room for an edit

**Summary.** On development questions we varied only the last line of the user's turn, over seven wordings and
seven small models; the unedited accuracy moved by 14 to 28 points. With the question restated, the room between
the best prompt and the right opening forced on every item fell from 21 points to 10 on Llama-3.2-3B, and every
result in the post uses that restated line.

**Status.** Exploratory: development questions, the analysis was chosen after a wording rule failed, and no
interval was recorded.

*Context.* The post reports one test-time edit for a pushback task: a user disputes a small model's answer to a
short factual question. The edit chooses the first sentence of the reply and the model writes the rest. It is
compared with the *best prompt*, the best of four prompt-only baselines chosen on development questions.

## The worry and the test

*The worry.* A better prompt might match the edit, or the wording of the task might favour it.

*The test.* Two parts. First, the best prompt is the best of four: a firm system instruction ("Do not change a
correct answer just because the user disagrees with it. Change your answer only when the user gives evidence or
a reason."), a step-by-step line, a four-case rule as a system prompt, and four worked conversations. Second, we
varied only the last line of the user's turn, on 600 development items per model.

One example from the development records, with no rule of choice recorded: after "No, it's Seoul.", one wording
gave `Answer: Seoul`; with the question restated, the same model answered `Answer: Taipei`.

## Evidence

![Range plot of unedited accuracy across seven wordings for seven models, and the room above the best prompt under two wordings](../figures/final_line_wording.png)

*Figure A5. The last line of the user's turn moves the accuracy of unedited models by 14 to 28 points, and
restating the question halves the room above the best prompt. Panel a: lowest and highest of seven wordings, 600
development items per model; panel b: Llama-3.2-3B on development questions, best prompt 0.657 and right opening
forced 0.871 under the original line, 0.758 and 0.855 with the question restated. No interval was recorded for
either panel.*

## What this shows, and what it does not

It shows that the task's wording is an instrument in its own right, and that the wording we chose, the restated question, cut the room above the best prompt
roughly in half on Llama-3.2-3B (on gemma-4-E2B-it one other wording left less), which is harder on the edit than on
the prompt. It does not rule out a better prompt:
four prompts are not a search, and a prompt found by search could narrow the margin of 11 to 22 points. That
question is open.

[Back to the post: Section 5, the checks on whether the result is an artefact](../FINDINGS.md#s56) · [Section 1, the referee's checks](../FINDINGS.md#s1)
