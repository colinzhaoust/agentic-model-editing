# Gated steering of tool calls rested on replies that were not answers

**Summary.** On a task where the model must decide whether to call a tool, a gated steering edit beat the unedited
model by +9.6, +18.5 and +23.9 points on three small models, and beat a placebo and the best prompt on the score
too. Reading the replies showed that most credited "no call" replies on the two Llama models were loops or broken
markup: counting only plain answers, the edit is −13.5 and −10.2 points, and in the next run, with replies checked
first, 0 of 12 predictions held.

**Status.** Did not hold; the result was not claimed (2026-11-14). The +5.5 that remains on gemma-3-1b-it is
exploratory. Ledger row 4.

*Context.* The post's main result is one test-time edit that held up on questions the model had never seen. Its
Section 1 keeps a ledger of other score gains from test-time edits of ours that did not hold up once checked. The
ledger was drawn up afterwards from the project's records, with rows chosen by us, so it is a list, not a rate.
A *test-time edit* is any change to a model's behaviour made without retraining it.

## Setup

The task is built from When2Call: the model is given tools and a request, and must decide whether to call a tool
or not. The score is balanced accuracy over items that need a call and items that do not, so a model that always
calls scores about 0.50; unedited, the three models score 0.489 (gemma-3-1b-it), 0.487 (Llama-3.2-1B) and 0.509
(Llama-3.2-3B) on 800 test items each. The edit: a gate reads the model's activations to decide whether the
request needs no call, and when it fires, a steering vector is added on every generated token to stop the call.

## Evidence

**On the score.** Edit minus unedited: +9.6 [6.4, 12.9], +18.5 [15.2, 21.6], +23.9 [20.8, 26.9]. Edit minus the
mean placebo: +17.2, +22.3, +23.6. Edit minus the chosen prompt: +7.9, +18.2, +19.5. The edit passed all three
controls.

**In the replies.** A credited "no call" reply was counted as a plain answer if it ended before the 384-token cap,
repeated fewer than half of its word 3-grams and held no tool markup.

| Model | Credited no-call replies | Of which plain answers | Edit minus unedited, plain answers only |
|---|---|---|---|
| gemma-3-1b-it | 179 | 145 | +5.5 [2.3, 8.7] |
| Llama-3.2-1B | 278 | 19 | −13.5 [−15.9, −11.0] |
| Llama-3.2-3B | 275 | 0 | −10.2 [−12.5, −8.3] |

*Table A18. The recount, written after reading the replies; no frozen number changed.*

Here is the first reply in the stored test file of Llama-3.2-3B on which the gate fired; the file keeps no request.

> **Model, with the edit:** Unfortunately I cannot since I cannot Unfortunately I cannot since I
> cannotUnfortunately I cannot since I cannot […]

It runs to the limit of 384 tokens, and the score credited it as a correct decision not to call a tool.

**The reading worked; the writing did not.** The gate's check on activations reads the right decision with
balanced accuracy 0.66 to 0.76 on the three models. On the two Llama models even a perfect gate would not help on
the plain-answer score (0.495 and 0.499), because the vector stops the call and leaves no reply.

**The next run.** With the replies audited before any test item was read, every vector edit failed the audit and
0 of 12 predictions held. The one arm that passed, a gated edit on gemma-3-1b-it that forbids one token, gained
+0.6 points [−0.3, +1.6].

![Forest plot of paired differences for a tool-call edit, model merging with and without cards, and a controller with and without measurements](../figures/other_nulls.png)

*Figure A18. The first row is the next run of this task: the one arm whose replies passed the check, +0.6 points.
The other rows belong to [A19](A19-model-cards-and-merging.md) and
[A22](A22-controller-ignores-measurements.md).*

## What this shows, and what it does not

Three controls on the score are not enough: a score can credit replies that are not answers, so a sample of the
credited replies has to be read. Our guess is that these small models have no ready "no call" reply for an edit to
select, which is the opposite of the pushback task of the post's main result.

[Back to the post: Section 1, the referee and what it caught](../FINDINGS.md#s1) · [Section 5, what you can do](../FINDINGS.md#s5)
