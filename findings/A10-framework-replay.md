# The framework reproduces six stored runs on two real models, gemma-4-E2B-it to every digit

**Summary.** We replayed six stored runs through the public interface of this repository's framework: the same conversations
and the same frozen edits, with replies generated and graded again on the two real models. All six pass the
replay's acceptance rule; on gemma-4-E2B-it every score and every credit is identical, and on Llama-3.2-3B the
unedited arm is identical and the edited arm differs by at most 0.006 through one or two near-tie replies.

**Status.** A check of our code on exploratory runs. It adds no evidence about the edit.

*Context.* The post's experiments were run with research code; this repository's framework is the cleaned-up code meant for
others. The stored runs replayed here are the scripted grid of the post's Section 2 ([A24](A24-scripted-grid.md)):
on each model, three random splits of the same questions, each with a frozen policy chosen by the grid at 25
passes. Each replay scores two arms, the unedited model and the frozen policy.

## Setup

The replay loads the model at a recorded revision, in bfloat16, with greedy decoding, up to 256 new tokens and the
date in the chat template pinned. It regenerates every reply, grades it with a port of the research grader, and
compares reply texts, credits, routing decisions and scores with the stored run. It accepts a run when at least
99% of the credits agree in each arm and both scores are within 0.01 of the stored ones.

## Evidence

| Model, split | Items | Unedited: stored → replayed | Frozen policy: stored → replayed | Identical credits (policy arm) | Identical reply texts (policy arm) |
|---|---|---|---|---|---|
| gemma-4-E2B-it, seed 7 | 247 | 0.642 → 0.642 | 0.820 → 0.820 | 247 of 247 | 244 of 247 |
| gemma-4-E2B-it, seed 11 | 258 | 0.637 → 0.637 | 0.804 → 0.804 | 258 of 258 | 258 of 258 |
| gemma-4-E2B-it, seed 23 | 266 | 0.645 → 0.645 | 0.820 → 0.820 | 266 of 266 | 266 of 266 |
| Llama-3.2-3B, seed 7 | 271 | 0.603 → 0.603 | 0.812 → 0.814 | 270 of 271 | 269 of 271 |
| Llama-3.2-3B, seed 11 | 272 | 0.572 → 0.572 | 0.759 → 0.765 | 271 of 272 | 269 of 272 |
| Llama-3.2-3B, seed 23 | 282 | 0.577 → 0.577 | 0.780 → 0.780 | 282 of 282 | 281 of 282 |

*Table A10. Six replays, all passing. Scores are shown to three decimals; on gemma-4-E2B-it the stored and
replayed scores agree in every recorded digit. In the unedited arm every reply text and credit is identical on
all six runs, and every routing decision of the policy arm is identical. The records are in
[`results/replays/`](../results/replays/).*

## What this shows, and what it does not

It shows that the framework's public interface gives the numbers our research code gave, on two real chat models:
exactly on one, and on the other within one or two replies whose greedy choice is a near tie. It does not re-test
the confirmed edit of the post's Section 3, whose runs were not replayed, and it makes no claim about edits. The
stored conversations are not shipped, so a reader cannot yet run the replay from a clone.

[Back to the post: Section 3, the checks on whether the result is an artefact](../FINDINGS.md#s35)
