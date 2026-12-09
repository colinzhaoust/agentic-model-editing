# Model cards help an agent merge models, but not past a black-box search

**Summary.** An agent that read descriptive cards of five fine-tuned Llama-3.2-3B models merged them better than
the same agent without cards, by +3.4 points [1.1, 5.7]. But it did not beat a black-box search at the same budget
(−0.2 [−3.3, +2.9]), and a random search did about as well as either.

**Status.** The claim "cards beat a black-box search" did not hold. The smaller gain, cards against no cards,
stands. Ledger row 5, a claim about an agent rather than a gain from an edit.

*Context.* The post's main result is one test-time edit that held up on questions the model had never seen. Its
Section 1 keeps a ledger of other score gains from test-time edits of ours that did not hold up once checked. The
ledger was drawn up afterwards from the project's records, with rows chosen by us, so it is a list, not a rate.
A *test-time edit* is any change to a model's behaviour made without retraining it.

## Setup

Five fine-tuned Llama-3.2-3B models, each a specialist, are merged into one by choosing their weights. Each method
had the same budget of 30 passes (sessions used 19 to 25). The methods: an agent that reads a descriptive card for each
model; the same agent without cards; CMA-ES, a black-box search; a random search. Each ran with three seeds. The
score is the merged model's accuracy on sealed items, scaled by the specialists' own accuracies.

## Evidence

| Method (mean of three seeds) | Score on sealed items |
|---|---|
| Agent with cards | 88.8 |
| Agent without cards | 85.4 |
| CMA-ES | 89.1 |
| Random search | 88.7 |

*Table A19. Cards minus no cards: +3.4 [1.1, 5.7] (per seed +0.6, +2.1, +7.5; only the third clears zero alone).
Cards minus CMA-ES: −0.2 [−3.3, +2.9]. No cards minus CMA-ES: −3.7 [−6.7, −0.8]. Intervals: paired bootstrap
stratified by source, 4,000 draws, pooled over three seeds.*

![Forest plot of paired differences for a tool-call edit, model merging with and without cards, and a controller with and without measurements](../figures/other_nulls.png)

*Figure A19. Rows 2 and 3 are this finding: the agent with cards against CMA-ES (−0.2) and against itself without
cards (+3.4). Each row is a paired difference in points with its 95% interval. The other rows belong to
[A18](A18-replies-not-answers.md) and [A22](A22-controller-ignores-measurements.md).*

## What this shows, and what it does not

With cards the agent is not distinguishable from a black-box search (−0.2 [−3.3, +2.9]); without them it is below. Because a random search at this
budget did about as well as either, the setting may leave little for an informed choice to win, so this is weak
evidence about agents in general.

[Back to the post: Section 1, the referee's checks](../FINDINGS.md#s1)
