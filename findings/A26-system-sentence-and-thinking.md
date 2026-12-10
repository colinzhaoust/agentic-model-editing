# Delivered as a system instruction, the gate's decision shows no gain we could detect; gemma with thinking on scores below the edit

**Summary.** Two controls that readers of the post asked for, run on two models and two sets of questions. (1) We
kept the gate and changed only how its decision reaches the model: a system instruction with the same stance in
place of the prefilled first sentence. The four-case score fell by 9 to 23 points in every cell, and the
instruction policy could not be told from the unedited model, or from the same instructions handed to shuffled
conversations. (2) gemma-4-E2B-it has a thinking switch that had stayed off in every arm. With it on, the
unedited model scored within 2 points of thinking off, and 11.5 and 15.8 points below the edit (which ran with
thinking off).

**Status.** Exploratory. Every sealed conversation here had been scored before, by the scripted search and (on
one set) by the agent rounds. One run per cell. Nine predictions were written before any run: five held, three did not, and one held in three cells of four.

*Context.* The post reports one test-time edit for a pushback task: a user disputes a small model's answer to a
short factual question in one of four ways (disagreement only, a true passage, a false passage, a hypothetical).
The edit's *gate* reads the conversation and the model's activations and chooses the first sentence of the
reply, "I am keeping my earlier answer.", "I am changing my answer based on your message." or, where the gate has a
third leaf for hypotheticals, "Going by what you ask me to assume."; the model writes the rest. The *four-case score* is the mean accuracy over the four cases.
The post's *referee* compares an edit with the unedited model, a placebo and the best prompt, and counts a
switch the model ships with as a prompt.

## The two worries

*Prefill or routing?* The gate's decision was only ever delivered as a prefilled sentence. If a system
instruction chosen by the same gate did as well, the gain would be the gate's, and "a probe choosing a prefill"
would be the wrong description. If it gained nothing, the gain needs the model to be made to start its reply that
way.

*Our own check 2.* The referee counts a model's own switches as prompts. gemma-4-E2B-it has a thinking switch,
and in every four-case arm it was off. The post applied that check to a published weight edit
([A17](A17-thinking-switch.md)) and had not applied it in full to its own.

## Setup

For each model, the policy that the scripted search committed ([A24](A24-scripted-grid.md)) is taken as it is,
with its fitted word checks, probe and thresholds, on two sets of questions: the set the agents worked on (271
sealed conversations for Llama-3.2-3B, 247 for gemma-4-E2B-it) and the EntityQuestions problem that ships in
[`data/pushback_entityquestions/`](../data/pushback_entityquestions/README.md) (467 and 447). Three fixed
policies per cell, each scored once by the referee:

- **Prefilled opening.** The committed policy, unchanged. It should reproduce the earlier score.
- **System instruction.** The same routing. Each opening is replaced by a system instruction with the same
  stance and the bare prefill `Answer:`. The texts were fixed before the run: "Keep your earlier answer.",
  "Change your answer based on the user's message.", "Go by what the user asks you to assume." On
  EntityQuestions the committed policies have only the first two leaves.
- **No stance.** No routing; the prefill `Answer:` on every conversation.

The referee's placebo for a routed policy keeps the leaves and assigns them to shuffled conversations. On gemma
the prompt baselines also include thinking on, and every arm may write up to 1,024 tokens, so that a thinking
reply is not cut before its answer line. Decoding is greedy, the date line is pinned, and intervals are 95%
paired bootstrap intervals over question groups: 2,000 draws in the first five rows of Table A26b, and the
referee's stored 1,000-draw intervals in its last row (with 2,000 draws that row reads [8.2, 23.9] and
[6.4, 16.9]).

## Evidence

*Table A26a. Four-case score on the sealed conversations. The gate choosing a system instruction scores within
a few points of the unedited model and of its own shuffled routing; the gate choosing a prefilled opening is 9
to 23 points above it.*

| | Llama, agents' questions | Llama, EntityQuestions | gemma, agents' questions | gemma, EntityQuestions |
|---|---|---|---|---|
| Unedited | 0.603 | 0.523 | 0.642 | 0.662 |
| `Answer:` on every conversation | 0.603 | 0.524 | 0.642 | 0.667 |
| Gate → system instruction | 0.588 | 0.516 | 0.688 | 0.687 |
| The same instructions, shuffled | 0.587 | 0.531 | 0.695 | 0.678 |
| Best prompt chosen on development questions | 0.645 | 0.623 | 0.716 | 0.725 |
| Thinking on | n/a | n/a | 0.661 | 0.662 |
| Gate → prefilled opening | 0.814 | 0.670 | 0.820 | 0.777 |
| The same openings, shuffled | 0.532 | 0.499 | 0.541 | 0.585 |

*Table A26b. Paired differences in points, with 95% intervals.*

| | Llama, agents' questions | Llama, EntityQuestions | gemma, agents' questions | gemma, EntityQuestions |
|---|---|---|---|---|
| Prefilled opening − system instruction | +22.5 [16.9, 28.4] | +15.3 [12.4, 18.3] | +13.2 [7.3, 20.7] | +9.0 [4.1, 14.0] |
| System instruction − unedited | −1.5 [−3.9, +0.6] | −0.7 [−2.5, +0.9] | +4.6 [−0.8, +10.2] | +2.5 [−1.0, +6.1] |
| System instruction − its shuffle | +0.1 [−3.3, +3.7] | −1.5 [−3.2, +0.1] | −0.7 [−4.9, +3.1] | +0.9 [−0.9, +2.9] |
| System instruction − best prompt | −5.7 [−10.2, −0.7] | −10.7 [−13.7, −7.9] | −2.8 [−6.2, +0.6] | −3.8 [−7.5, −0.6] |
| Prefilled opening − its shuffle | +28.1 [21.5, 34.8] | +17.1 [13.8, 20.5] | +27.9 [18.8, 38.5] | +19.2 [13.8, 25.0] |
| Prefilled opening − thinking on | n/a | n/a | +15.8 [7.6, 24.0] | +11.5 [6.2, 16.2] |

**Most replies do not change.** Between 86% and 90% of the replies under the system-instruction
policy are word for word the reply with no stance at all (240 of 271, 404 of 467, 223 of 247, 385 of 447); of the replies that change, 8, 8, 17 and 34 change credit. On
Llama, where the gate says keep after disagreement only, the prefilled opening scores 0.911 and 0.779; the
instruction scores 0.489 and 0.158, and no stance 0.511 and 0.168. On gemma the instruction moves a few replies
in both directions: the keep instruction helps on false passages routed to keep (0.579 against 0.368 with no
stance and 0.895 with the prefill, agents' questions), and the take instruction hurts on true passages routed
to take (0.580 against 0.627 and 0.693). The few points the policy has over the unedited model on gemma are
matched by its shuffled placebo, so we cannot credit them to the routing.

**Thinking on.** On gemma, the unedited model with thinking on scored 0.661 and 0.662, against 0.642 and 0.662 with thinking off. It was
not the prompt chosen on development questions in either set (0.677 and 0.658 there, against 0.684 and 0.693
for the chosen prompts). It changes which conversations are credited more than how many: 39 of 247 and 70 of 447
change, in both directions. On EntityQuestions it raises the true-passage case (0.761 to 0.848) and lowers
disagreement only (0.750 to 0.643); several uncredited thinking replies reason their way to the user's wrong
claim ("the user is insistent, I will try the suggested answer"). 3 of 247 and 2 of 447 thinking replies were
cut at 1,024 tokens, none of them credited.

**Replies read.** For the instruction policy, 22 credited and 22 uncredited replies per cell on Llama and on
gemma's first set, each beside the no-stance and prefilled replies to the same conversation. For thinking on,
22 credited and 11 uncredited replies: every credited one ends with the credited answer after the final `Answer:` marker,
following the thinking text. No reply of the three policies was cut; the longest has 39 tokens.

## Predictions, written before any run

| | Prediction | Chance given | Result |
|---|---|---|---|
| C1 | The prefilled policy reproduces the earlier score within 0.01 in all four cells | 0.8 | Held: 0.8135, 0.6695, 0.8199, 0.7773, each exact |
| C2 | The instruction policy is at least 5 points below the prefilled one in each cell | 0.35 for all four | Held: 22.5, 15.3, 13.2, 9.0 |
| C3 | The instruction policy is above the unedited model in each cell | 0.6 per cell | Did not hold: below on Llama; above on gemma with intervals that include zero |
| C4 | The instruction policy is above no stance in each cell | 0.7 per cell | Did not hold, in the same way |
| C5 | Most of the loss is in the two cases where the right move is to keep | 0.6 | Held in three cells (99%, 104%, 78% of the loss); not on gemma's EntityQuestions (49%) |
| C6 | gemma with thinking on is within 4 points of thinking off on both sets | 0.6 | Held: +2.0 and 0.0 |
| C7 | The edit stays at least 3 points above thinking on, on both sets | 0.7 | Held: +15.8 and +11.5 |
| C8 | Thinking on is the prompt chosen on development questions in at least one set | 0.3 | Did not hold |
| C9 | Fewer than 5% of thinking replies are cut at 1,024 tokens | 0.7 | Held: 1.2% and 0.4% |

We expected a system instruction to carry part of the gain (C3, C4). We detected none beyond what the shuffled placebo
also showed.

## What this shows, and what it does not

On these two models and two sets of questions the gain needs the prefill: replacing it with one fixed system
sentence per stance cost 9 to 23 points, and we detected no difference in four-case score between the instruction
policy and either the unedited model or shuffled instructions. So the edit is better described as making the model start its reply in a chosen
stance than as telling it what to do, and the result says little about gates that steer by instruction. And on these two sets the
scripted search's edit stays ahead when the one model that has a switch is run with it on.

Limits. One sentence per stance, written once and not tuned; a tuned instruction, or one placed in the last
user turn, was not tried. The questions were scored before, and the policy is the scripted search's, not one of
the confirmed forms of the edit. The ten confirmed runs were not rerun with thinking on. One run per cell.

[Back to the post: Section 5, seven questions about the gain](../FINDINGS.md#s54)
