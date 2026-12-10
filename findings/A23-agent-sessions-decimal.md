# On decimal comparison, 2 of 9 agent sessions lost to a scripted recipe, 6 were level and 1 won at a cost

**Summary.** Agent sessions with a budget of 25 passes and two scripted recipes as tools were compared with the
best scripted recipe, on 200 held-out decimal-comparison items on three small models. Two sessions lost, six were
level and one beat it while lowering a control task; the claim that sessions beat the best script did not hold,
and the comparison was not on equal footing, because the scripted reference ran unmetered.

**Status.** Exploratory; the claim "sessions beat the best scripted recipe" did not hold. Ledger row 6.

*Context.* The post's last finding is the fair comparison of an agent and a script, with the same tools, the same
budget of passes and one confirmation each, on its main task ([A25](A25-agent-vs-script.md)). This is an older,
partial attempt on another task. A *pass* is one request to run the model under one setting over one set of
conversations: the unit of an agent's budget.

<img src="../assets/sketches/S08-equal-footing.png" alt="Three hand-drawn panels with an agent on the left and a script on the right: both reach into one toolbox, both hold the same strip of pass tickets, and each hands one edit to the referee, who holds one sealed envelope. A large question mark stands above the referee; the sketch shows no winner." width="850">

*Sketch A23. An agent and a script can be compared only when they get the same tools, the same pass budget and one
confirmation each.*

## Setup

The task: which of two decimals is larger, such as 9.8 and 9.11, on 200 held-out items. Each session was a
language model with a budget of 25 passes and two scripted recipes as tools: a steering vector made from the
difference of mean activations, and a scan that ablates one attention head. Three sessions per model, on
Llama-3.2-3B, Llama-3.2-1B and gemma-3-1b-it. Each is compared with the best scripted recipe on that model.

## Evidence

![Forest plot of agent session minus best scripted recipe for three models, three sessions each](../figures/agents_vs_script.png)

*Figure A23. Of 9 agent sessions, 2 lost to the best scripted recipe, 6 were level with it and 1 beat it while
lowering a control task. Bars are 95% paired bootstrap intervals on 200 items. Open markers are sessions that
submitted nothing and score as the unedited model.*

| Model | Unedited | Best scripted recipe | Sessions minus the recipe, in points |
|---|---|---|---|
| Llama-3.2-3B | 0.775 | 0.950 (steering) | −10.5, −9.5, −2.5 |
| Llama-3.2-1B | 0.665 | 0.835 (one head ablated) | −0.5, −0.5, −2.0 |
| gemma-3-1b-it | 0.810 | 0.850 | −4.0 (nothing submitted), +7.0, −4.0 (nothing submitted) |

*Table A23. The nine sessions. The gemma-3-1b-it session at +7.0 [1.0, 13.5] lowered a control task by 4.5
points [−7.5, −1.5].*

On Llama-3.2-3B the two losing sessions spent their budget on conditional variants of the steering recipe that
scored below the plain recipe. On Llama-3.2-1B the sessions converged on the head the scan finds. On gemma-3-1b-it
two different agents picked the same head out of the scan; what the agents added there was choosing a head with
their own checks, not editing beyond the recipes.

## How this comparison may be unfair to each side

To the agents, because the scripted reference on Llama-3.2-3B ran offline and unmetered, with a marker in the
prompt that the agents did not have, and was picked as the best recipe by its score on the sealed items, while a
metered scripted runner with the same 25 passes submitted nothing on that model. To the script, because the sessions shown are
reruns after a defect in one tool was fixed; as first run, they lost on both Llama models.

## What this shows, and what it does not

On this task, recipes given to an agent were not used better than the recipes run alone. It does not answer the
post's question: the budgets were not matched, there were three sessions per model, and the task is not the one of
the main result. The fair comparison is set up in [A24](A24-scripted-grid.md).

[Back to the post: Section 4, agents against our script](../FINDINGS.md#s4) · [Section 1, the ledger](../FINDINGS.md#s1)
