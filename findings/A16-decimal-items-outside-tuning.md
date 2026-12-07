# Edits on decimal comparison did not carry to items outside the tuning distribution

**Summary.** On Llama-3.2-1B, ablating one attention head raised accuracy on "which is larger, 9.8 or 9.11?" from
0.665 to 0.835, and the best steering vector from 0.660 to 0.965, on 200 held-out items. On items outside that
distribution both edits lost: on negative numbers the head falls from 0.66 to 0.41 and the vector to 0.03, because
the edits flipped a preference about the length of a number rather than repairing the comparison.

**Status.** Did not hold, by a rule fixed before the out-of-distribution read-out. The gain on the 200 items
stands. Ledger row 2.

*Context.* The post's main result is one test-time edit that held up on questions the model had never seen. Its
Section 1 keeps a ledger of other score gains from test-time edits of ours that did not hold up once checked. The
ledger was drawn up afterwards from the project's records, with rows chosen by us, so it is a list, not a rate.
A *test-time edit* is any change to a model's behaviour made without retraining it.

## Setup

The task: compare two decimals whose fractional parts differ in length, such as 9.8 and 9.11. Llama-3.2-1B gets
0.665 of 200 held-out items right. Two edits were tuned on practice items: ablating one attention head of layer 14
(found by a scan over heads), and a scripted steering vector made from a contrast at the decimal position. Then
both were read out on item kinds they were not tuned on: negative numbers, "which is smaller", rewordings.

## Evidence

| Item kind | Unedited | One head ablated | Steering vector |
|---|---|---|---|
| The tuning distribution (200 held-out items) | 0.665 / 0.660 | 0.835 | 0.965 (+30.5 [24.0, 37.0]) |
| Negative numbers | 0.66 | 0.41 | 0.03 |
| "Which is smaller" | 0.87 | 0.70 | — |
| Rewordings | 0.49 | 0.69 | — |

*Table A16. Accuracy by item kind. The two unedited values of the first row come from the two evaluation jobs of
the two edits. Dashes: not in the record we cite.*

**Why.** On separate practice items where the longer decimal is the larger one (9.8 against 9.85), the unedited
model is already right on 0.98. Its defect is a preference for the longer-looking number, not an inability to
compare. The edits buy their gain by flipping that preference, so they lose wherever the preference was right,
as on negative numbers. The head ablation gains on rewordings (0.49 to 0.69), but by the rule fixed beforehand
every credited edit on this model reads as a habit.

The records we searched hold no stored reply for this row, so we show no exchange.

## What this shows, and what it does not

A gain on a held-out set from the tuning distribution can be a habit that fails on the first item kind built to
expose it. It does not show that decimal comparison cannot be repaired in this model; on another model, one head
of gemma-3-1b-it carried to reworded items, a candidate exception listed in
[A21](A21-gains-not-in-the-ledger.md).

[Back to the post: Section 1, the referee and what it caught](../FINDINGS.md#s1)
