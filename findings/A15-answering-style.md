# A +34-point gain from scaling a training stage came from a change of answering style

**Summary.** On OLMo-2-13B, adding 1.6 times the weight change of the preference-training stage to the model
before that stage raised GSM8K accuracy by 34.4 points on 500 items; 30.4 of those points came from items on which
the model stopped answering with a code block and an invented output. With one prompt that fixes the answering
style on both models, the gain is +0.8 points [−1.7, +3.3].

**Status.** Did not hold. Ledger row 1; the claim that scaling a training stage adds ability was withdrawn on
2026-10-13.

*Context.* The post's main result is one test-time edit that held up on questions the model had never seen. Its
Section 1 keeps a ledger of other score gains from test-time edits of ours that did not hold up once checked. The
ledger was drawn up afterwards from the project's records, with rows chosen by us, so it is a list, not a rate.
A *test-time edit* is any change to a model's behaviour made without retraining it.

## Setup

A training stage changes a model's weights. We took that change, for the preference-training stage (DPO) of
OLMo-2-13B, and added it to the model before the stage (the SFT model) at several doses: 0 is the SFT model, 1 is
the trained stage, and 1.6 goes past it. On GSM8K, 500 items, greedy decoding, the 1.6× model scored 34.4 points
above the SFT model.

## Evidence

**The answering style.** The SFT model answers 70% of items with a fenced Python block followed by an invented
`output` block, and it is right on 0.415 of those against 0.841 of its prose answers. Along the dose axis the
share of such answers falls, and accuracy stops rising once they are gone.

| Dose of the stage's weight change | 0 | 1 | 1.3 | 1.6 | 2 | 2.5 |
|---|---|---|---|---|---|---|
| Share of answers with an invented code output | 0.70 | 0.48 | 0.38 | 0.10 | 0.07 | 0.00 |

*Table A15. The dose removes a habit. Of the 34.4 points, 30.4 come from items that switch answering style.*

**The control.** One appended sentence fixes the style on every model: "Write your reasoning in plain prose with
the arithmetic written out. Do not write code." Under it the SFT model scores 0.878 and the 1.6× model 0.886:
+0.8 points [−1.7, +3.3], with 22 items gained and 18 lost. The interval is derived from these counts; the record
holds none. A random weight change of the same size did nothing: seven such arms average 0.552.

**Two other cells.** With the answering style fixed by a prompt, the best dose gains +1.0 points [−0.8, +2.8] over
the trained stage on OLMo-2-7B (GSM8K) and +1.8 [−2.2, +5.8] on OLMo-2-13B (MATH-500).

![Forest plot of edit minus control for two weight-dose settings and one steering vector](../figures/capability_controls.png)

*Figure A15. With the answering style fixed by a prompt, the best dose of the scaled training stage gains +1.0
points on OLMo-2-7B (GSM8K) and +1.8 on OLMo-2-13B (MATH-500); the third row belongs to another ledger row, the
steering vector of [A17](A17-thinking-switch.md). Each row is the edit minus its control with a 95% interval.*

The records we searched hold no stored reply from these runs, so we show no exchange.

## What this shows, and what it does not

A weight edit can raise a benchmark score by changing how a model answers rather than what it can compute, and a
one-sentence prompt can buy the same. It does not show that stage scaling never adds anything: the intervals
leave room for a gain of a few points, and only these cells were tested.

[Back to the post: Section 1, the referee and what it caught](../FINDINGS.md#s1)
