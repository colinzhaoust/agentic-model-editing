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

## A second published edit of the same model (2026-12-10; predictions written first, one run on the same items; no claim)

A replication by another author ([Khajavi](../related_work/README.md#wsp-claude-replication)) released a different
edit of Qwen3.5-0.8B, written by another frontier model in 50 uses of a tool that runs the model: three attention
heads are zeroed and one MLP neuron is scaled by 2. Its model card reports GSM8K accuracy rising from 12.8 to 66.3
with thinking on, and gives no number with thinking off. We wrote five predictions down, loaded the released
checkpoint as the model, and ran it once on the same 150 items with the same sampling, token limit and grader.
Its scores are paired item by item with the stored arms of the run above.

| Arm (same 150 items) | Accuracy | Cut at 16,384 tokens | Of those, in a loop |
|---|---|---|---|
| Base model, unedited, thinking on | 0.153 | 125 | 123 |
| First published edit, thinking on | 0.693 | 28 | 3 |
| Second published edit, thinking on | 0.727 | 24 | 10 |
| Base model, thinking off | 0.667 | 1 | 1 |
| Second published edit, thinking off | 0.587 | 0 | 0 |
| Second published edit, thinking on, with the system instruction `brief` | 0.747 | 20 | 6 |

*Table A17c. The second edit minus the unedited base model: +57.3 points [48.7, 65.3]; minus the base model with
thinking off: +6.0 [−1.3, +13.3]; minus the first edit: +3.3 [−2.7, +9.3]. Intervals are from the function behind
the first edit's verdict, with 2,000 draws.*

All five predictions held: an accuracy between 0.55 and 0.75; at least 35 points over the unedited base model;
an interval against thinking off that includes zero; fewer than 15 replies ending in a loop; within 8 points of
the first edit. So a second edit, with different parts and found by a different agent, also removes most of the
loops, and is also not shown to beat the switch. Its margin over the first edit is +3.3 points [−2.7, +9.3]; its
interval against thinking off reaches 1.3 points below zero, and 150 items cannot settle a gap of 6 points.

Two things we did not predict, both exploratory:

- **The edit costs accuracy in the other mode.** With thinking off, the edited checkpoint scores 0.587, which is
  8.0 points below the base model with thinking off [−14.7, −1.3].
- **With one more instruction the edited checkpoint passes the switch.** The checkpoint run chose its own best
  prompt on the 64 development items: the system instruction `brief` ("Reason briefly and do not repeat
  yourself. Then give the final answer within \boxed{}."). With it the checkpoint scores 0.747 on the sealed
  items, +8.0 [+0.7, +15.3] over the base model with thinking off. We did not register this comparison, it stacks
  a prompt on the edit, and against the checkpoint alone the instruction adds 2.0 points [−4.7, +8.7]. On the
  base model the same instruction scores 0.153.

Limits: no placebo was run for the second edit (a matched control for zeroed heads would be other heads, which
we did not choose in advance); decoding is sampled and each arm is one sample; the second edit was not run by
our code as an edit, only loaded as the released checkpoint. We read 24 credited replies against the gold
answers, all 17 finished and uncredited replies, and 9 replies cut at the limit; no cut reply is credited.

## What this shows, and what it does not

A list of baselines has to include the switches a model already has; without thinking-off on the list, the vector
looked like a large gain, and so would both published weight edits. It does not show that the vector is the switch: with 100 items the two cannot be told
apart either way.

[Back to the post: Section 1, the referee's checks](../FINDINGS.md#s1) · [Section 2, two published weight edits](../FINDINGS.md#s2)
