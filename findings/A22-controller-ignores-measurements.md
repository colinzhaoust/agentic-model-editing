# A 7B controller ignored the measurements it was shown

**Summary.** Qwen2.5-7B-Instruct chose one edit out of six for each of 13 held-out task families, once after seeing
measurements of each edit and once from one-line descriptions; the measurements did not help (−0.6 points
[−2.2, +0.4]). Shown that an edit gave a valid format on 1 of 8 test items, it still chose that edit 9 times in
10, while a stronger model given the same measurements did better than the 7B by +5.1 [0.5, 11.2].

**Status.** Exploratory. Not a ledger row, because no gain from an edit appeared.

*Context.* The post asks, in the end, whether an agent finds better test-time edits than a script; a *controller*
is whatever chooses the edit. This finding concerns a small model as controller: can it use what it is shown
about the edits it chooses among?

## Setup

A menu of six edits. For each of 13 held-out task families, the controller picks one edit. In one arm it sees
measurements of each edit on a few items (for example how often the output had a valid format); in the other it
sees only a one-line description of each edit. The comparison is paired over the task families.

## Evidence

![Forest plot of paired differences for a tool-call edit, model merging with and without cards, and a controller with and without measurements](../figures/other_nulls.png)

*Figure A22. Rows 4 and 5 are this finding: the 7B controller shown measurements minus shown descriptions (−0.6),
and a stronger model minus the 7B, both reading the same measurements (+5.1). Each row is a paired difference in
points with its 95% interval over 13 held-out task families. The other rows belong to
[A18](A18-replies-not-answers.md) and [A19](A19-model-cards-and-merging.md).*

One instance from the records: on one task family the 7B was shown that an edit gave a valid format on 1 of 8
items, against 8 of 8 for another, and it still chose the first edit 9 times in 10.

## What this shows, and what it does not

A small controller can ignore plain evidence that is put in front of it, so giving a controller measurements is
not the same as having it use them. It does not show that measurements are useless: a stronger model used them.
It is one menu, one task set and one 7B model.

[Back to the post: Section 1, the referee and what it caught](../FINDINGS.md#s1)
