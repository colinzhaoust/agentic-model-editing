# Reading activations is worth 5 to 8 points on Llama-3.2-3B, and only 2 to 5 on gemma-4-E2B-it

**Summary.** We replaced the gate's third check, a linear fit on the model's activations, by a bag-of-words model
of the user's message, and kept everything else. On Llama-3.2-3B the full gate wins by 5 to 8 points in every
plotted run (4.3 in the one run outside them, [A1](A1-runs-and-revisions.md)); on gemma-4-E2B-it it wins by 2 to 5, and in the first run by 2.0 points where we had predicted 3 or more.

**Status.** Measured in the confirmed runs, on unseen questions. The prediction for gemma-4-E2B-it in the first
run did not hold.

*Context.* The post reports one test-time edit for a pushback task: a user disputes a small model's answer to a
short factual question in one of four ways. The edit's *gate* has three checks (is there a passage; is it a
hypothetical; does it conflict with an answer the model had right) and chooses the first sentence of the reply,
"I am keeping my earlier answer." or "I am changing my answer based on your message."; the model writes the rest.
The third check reads the model's activations.

## The worry and the test

*The worry.* Which questions a model knows is partly visible in the question's wording. A gate could exploit
that without reading any activation, and then "reads the model's internals" would be an empty description.

*The test.* The same edit, with the third check replaced by a bag-of-words model of the message. The last run
had no words-only arm.

## Evidence

![Forest plot of the gate minus the words-only gate for four runs and two models](../figures/words_only_gate.png)

*Figure A4. Reading activations is worth 5 to 8 points on Llama-3.2-3B (5.5 to 7.7) and 2 to 5 on
gemma-4-E2B-it (2.0 to 4.6). Bars are 95% paired bootstrap intervals. The dotted line is the 3-point bar set
before the first run.*

In the first run, gemma-4-E2B-it: +2.0 points [0.6, 3.5], under the 3-point bar we had given a chance of 0.30.
On Llama-3.2-3B in the same run: +5.5 [4.0, 7.0], over the bar we had given a chance of 0.55.

## What this shows, and what it does not

On Llama-3.2-3B the activations carry information the words do not. On gemma-4-E2B-it most of the gate's work can
be done from the words alone, so the edit hardly needs the model's internals there. A stronger model of the text
than a bag of words could narrow the difference further; we did not test one.

[Back to the post: Section 5, the checks on whether the result is an artefact](../FINDINGS.md#s56) · [Section 5, how far choosing the opening can go](../FINDINGS.md#s57)
