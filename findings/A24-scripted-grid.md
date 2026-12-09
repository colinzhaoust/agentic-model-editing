# The scripted grid reaches 0.81 to 0.82 at 25 passes and does not move at 50 or 100

**Summary.** On the four-case pushback task, a fixed grid search with a budget of 25 passes gains 19 to 21 points
over the unedited model on Llama-3.2-3B and 17 to 18 on gemma-4-E2B-it, across three random splits of the same
questions, and twice or four times the budget freezes the same policy. It is the scripted half of the fair
comparison with an agent; the agent half is in [A25](A25-agent-vs-script.md).

**Status.** Exploratory: the questions had been used before, there is no prompt baseline in this mode, and the
numbers cannot be ranked against the confirmed result.

*Context.* The post's main result is a hand-built edit for a pushback task: a user disputes a small model's answer
in one of four ways, and the edit's gate chooses the first sentence of the reply ("I am keeping my earlier
answer." or "I am changing my answer based on your message."); the model writes the rest. The *four-case score*
is the mean accuracy over the four cases; always keeping, or always giving in, scores about 0.50. The open
question is whether an agent finds such edits better than a script.

## Setup

In a harness built in this repository's framework, an agent and a script get the same tools, the same budget of passes and the
same rule: confirm once, and submitting nothing scores as the unedited model.

<img src="../assets/sketches/S09-pass-budget.png" alt="Three hand-drawn panels: the agent pays one ticket into a meter on the model for one call, however many questions the call carries, and a gate takes three tickets, one to read and one for each of its two branches. With every ticket spent, the meter is closed and the next call is refused." width="850">

*Sketch A24. Every call that runs the model costs one pass, and when the budget is spent further calls are
refused.*

- One pass is one request to run the model under one fixed setting over one declared set of conversations.
  Passes are refused once the budget is spent.
- Four families of candidates: constant openings; mean steering at several layers; routers that pick an opening
  per item from the words; routers that pick it from the model's activations.
- At 25 passes the grid measures 42 candidates on Llama-3.2-3B and 34 on gemma-4-E2B-it. It keeps the candidates
  that do not lower true-passage accuracy on its selection split, takes the best, and confirms once.
- Passes above 25 all go to the steering family: 66 candidates at 50 passes and 114 at 100.

## Evidence

![Two panels: confirmation score of the scripted grid at three pass budgets, and at three sizes of fitting data](../figures/scripted_grid.png)

*Figure A24. The scripted grid reaches 0.81 to 0.82 at 25 passes and freezes the same policy at 50 and 100; with
smaller splits it chose a weaker policy. Bars are 95% bootstrap intervals over question groups, on 271
(Llama-3.2-3B) and 247 (gemma-4-E2B-it) confirmation conversations. Panel b is Llama-3.2-3B at 25 passes; its
120-group point rests on 196 conversations.*

| Split | Llama-3.2-3B: score (gain over unedited) | gemma-4-E2B-it: score (gain over unedited) |
|---|---|---|
| First (the one in the figure) | 0.812 (+20.9) | 0.820 (+17.8) |
| Second | 0.759 (+18.7) | 0.804 (+16.8) |
| Third | 0.780 (+20.4) | 0.820 (+17.5) |

*Table A24. The grid at 25 passes on three random splits of the same questions. The same kind of policy won each
time: a router that reads activations and chooses between fixed openings, the same kind of edit as the hand-built
one. On the first split the gain is +20.9 [15.5, 26.1] on Llama-3.2-3B and +17.8 [12.0, 23.4] on gemma-4-E2B-it.*

- None of the extra candidates at 50 and 100 passes won.
- One of the six grid searches broke the grid's own rule on confirmation: its policy took 3 fewer true passages of
  152 than the unedited model (115 against 118).
- **A small split misled us.** On smaller splits the grid chose a router that picks the opening from the words of
  the message, and it did nothing for false passages (panel b). We wrote that the script "has no answer" to them.
  At full size it chose a router that reads activations, so we withdrew the sentence.

These six stored runs are the ones the framework replays exactly ([A10](A10-framework-replay.md)).

## What this shows, and what it does not

A plain script, given the same tools an agent would get, finds the same kind of edit as our hand-built one at 25
passes. Because the score moves with the split, an agent has to be compared with the grid on the same split, as a
paired gain. It does not show how an agent would do, and its numbers cannot be set beside the confirmed result:
the questions were used before and there is no best prompt in this mode.

[Back to the post: Section 2, agents against our script](../FINDINGS.md#s2)
