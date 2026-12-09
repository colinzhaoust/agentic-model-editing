# An agent's steering vector was not shown to beat the model's own thinking switch

**Summary.** On Qwen3.5-0.8B, a steering vector built by an agent raised MATH-500 accuracy from 0.05 to 0.41 on 100
items, far above the best listed baseline (0.17). But turning the model's thinking mode off, with no edit, gives
0.40; the vector is +1.0 points [−10, +12] over that, so it was not shown to beat a switch the model already has.

**Status.** Did not hold. Ledger row 3; the thinking-switch control was added on 2026-11-07, and the vector is no
longer counted as beating the best baseline.

*Context.* The post's main result is one test-time edit that held up on questions the model had never seen. Its
Section 1 keeps a ledger of other score gains from test-time edits of ours that did not hold up once checked. The
ledger was drawn up afterwards from the project's records, with rows chosen by us, so it is a list, not a rate.
A *test-time edit* is any change to a model's behaviour made without retraining it.

## Setup

The model is Qwen3.5-0.8B with thinking mode on, a budget of 16k tokens, on 100 MATH-500 items. An agent session
built a steering vector. The best of the baselines listed at the time scored 0.17. The control added later is a
switch the model ships with: thinking mode off, no edit.

## Evidence

| Arm (same 100 items) | Accuracy |
|---|---|
| Unedited, thinking on | 0.05 |
| Best listed baseline | 0.17 |
| Agent's steering vector | 0.41 |
| Unedited, thinking off | 0.40 |

*Table A17. The vector minus thinking off: +1.0 points [−10, +12].*

![Forest plot of edit minus control for two weight-dose settings and one steering vector](../figures/capability_controls.png)

*Figure A17. The third row is this ledger row: the steering vector minus the model's own thinking switch, +1.0
points with a 95% interval of [−10, +12]. The first two rows belong to [A15](A15-answering-style.md).*

With 100 items the interval reaches 10 points either way, so the test cannot tell the vector from the switch.

## A published weight edit under the same control (2026-12-06; predictions written first, one run on unseen questions; no claim)

We then put a weight edit made by others before the same control. *Sparks of Weight-Space Programming* (Takehi et
al. 2026) released an edit that removes one direction from 64 columns of the MLP output matrix of layers 15 and
19 of the same model, and reports that it stops the model's loops. We wrote our predictions down first and ran it
once on 150 GSM8K test items we had never run through the model, with the thinking switch among the baselines
and a stricter grader: a reply cut at the token limit scores 0.

| Arm (same 150 items, thinking on unless stated) | Accuracy | Cut at 16,384 tokens |
|---|---|---|
| Unedited | 0.153 | 125 |
| The released edit | 0.693 | 28 |
| Placebo: a random direction, same columns and strength | 0.173 | 122 |
| Thinking off, no edit (chosen on 64 development items) | 0.667 | 1 |

*Table A17b. The edit minus the unedited model: +54.0 points [45.3, 61.3]; minus the placebo: +52.0 [44.7,
59.3]; minus thinking off: +2.7 [−5.3, +10.0]. The referee makes no claim.*

The edit is real: a random direction in the same columns does nothing, and the edit cuts the loops (3 of its 150
replies end in a word-for-word cycle, against 123 unedited). But on this score the edit is not shown to beat the switch the model ships with (+2.7 points, interval −5.3 to
+10.0), and the two take different routes: the edit keeps the long reasoning, about eight times the tokens, and is wrong on
fewer of the replies it finishes; the switch answers at once. The problem, the policy and the record are in
[`data/loops_gsm8k/`](../data/loops_gsm8k/README.md).

## What this shows, and what it does not

A list of baselines has to include the switches a model already has; without thinking-off on the list, the vector
looked like a large gain, and so would the published weight edit. It does not show that the vector is the switch: with 100 items the two cannot be told
apart either way.

[Back to the post: Section 1, the referee's checks](../FINDINGS.md#s1)
