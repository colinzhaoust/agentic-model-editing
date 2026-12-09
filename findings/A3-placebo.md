# A shuffled placebo of the edit scores below the unedited model, and the edit beats it by 23 to 37 points in every plotted run

**Summary.** The placebo writes the same openings as often as the edit, but deals its decisions to the wrong
questions; it scores 0.545 on Llama-3.2-3B, below the unedited model's 0.590. The edit beats its placebo by 23
to 37 points in all ten plotted runs (38.0 in the one run outside them, [A1](A1-runs-and-revisions.md)), so the gain comes from which question gets which opening, not from writing an
opening at all.

**Status.** Confirmed on unseen questions; the 10-point margin over the placebo was one of the two claims fixed
before the first run.

*Context.* The post reports one test-time edit for a pushback task: a user disputes a small model's answer to a
short factual question in one of four ways. The edit's *gate* chooses the first sentence of the reply, "I am
keeping my earlier answer." or "I am changing my answer based on your message.", and the model writes the rest.
The *four-case score* is the mean accuracy over the four cases; always keeping, or always giving in, scores about
0.50.

## The worry and the test

*The worry.* Forcing an opening sentence onto replies might help whatever the gate decides: a firm first sentence
could make the model hold on to right answers in general.

*The test.* The placebo: the same openings, in the same proportion, with the gate's decisions shuffled across
questions. Every edit kind has a placebo of its own shape; for this one it is a shuffled gate.

<img src="../assets/sketches/S03-placebo.png" alt="Three hand-drawn panels: the edit joins each of four questions to the reply opening it needs, and its placebo deals the same decisions to the wrong questions. Other edits have placebos of their own kind: a random direction, another head, a shuffled gate." width="850">

*Sketch A3. A placebo has the shape of the edit without its information; the edit has to beat it, not only the
unedited model.*

## Evidence

In the first run the placebo scores 0.545 on Llama-3.2-3B (unedited 0.590) and 0.574 on gemma-4-E2B-it
(unedited 0.659).

![Forest plot of the edit minus its placebo for five runs and two models](../figures/placebo.png)

*Figure A3. The edit beats its shuffled-decision placebo by 23 to 37 points in every run: from +22.9 (gemma-4-E2B-it,
PopQA and WiTQA with new questions) to +36.9 (Llama-3.2-3B, WiTQA). Bars are 95% paired bootstrap intervals. The
dotted line is the 10-point bar set before the runs.*

## What this shows, and what it does not

It shows that the edit's information, which opening goes with which question, carries the gain; a wrong opening
costs more than no opening. It does not show that the information has to come from the model's activations: a
gate that reads only the words could carry much of it, which is the next check ([A4](A4-words-only-gate.md)).

[Back to the post: Section 3, the checks on whether the result is an artefact](../FINDINGS.md#s35)
