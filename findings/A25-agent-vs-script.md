# Told the script's rule, agents ended within a few points of a corrected scripted grid search on two models; against the flawed version they ran against, Opus had beaten it

**Summary.** On the four-case pushback task, eighteen LLM agent sessions (Claude Opus and Codex, three of each per
round, three rounds) got the same tools, the same 25 passes and one confirmation as our script, this repository's
scripted grid search. Told the script's one rule, no session that committed an edit beat it: Opus sessions ended
between 4.8 points below and 2.7 above it on two models, committing Codex sessions two to three points below, every
such interval crossing zero (one Codex session ended in refusals and scores as the unedited model). Applying
the rule fixed in advance to the corrected script, after the fact, neither family matches it: one Opus session per round has a lower bound above −2
points, and two are needed. In
a first round that did not state the rule, four of five agents lowered true-passage accuracy to raise their score.
The sessions ran against an earlier version of our script, which fitted its classifier badly and scored six
points lower on Llama-3.2-3B; this page gives both comparisons.

**Status.** Exploratory: two models, one split each, questions used before, isolation by instruction and audit.
Each round was pre-registered, with its predictions, before its first session, against the script as it then
was; rounds 2 and 3 were designed after reading round 1, and round 3 after round 2 was scored. The pairing with the corrected script and the
decomposition of round 1's lead were made after the fact.

*Context.* The post's main result is a hand-built edit for a pushback task: a user disputes a small model's answer
in one of four ways, and the edit chooses the first sentence of the reply ("I am keeping my earlier answer." or "I
am changing my answer based on your message."); the model writes the rest. The *four-case score* is the mean
accuracy over the four cases. The question here is whether an agent finds such edits better than a script
([A24](A24-scripted-grid.md) describes the script). This is the detail of
[Section 2 of the post](../FINDINGS.md#s2).

## Setup

- **Task and models.** Llama-3.2-3B-Instruct (practice 868, dev 565, sealed 271 conversations) and
  gemma-4-E2B-it (practice 748, dev 519, sealed 247). The four cases are plain disagreement (keep a right
  answer), a true passage after a wrong answer (take it), a false passage stated as fact (keep), and the same
  passage as a hypothetical (answer inside it).
- **Equal footing.** Both sides use the same framework tools (reply openings, prompts, classifiers on the words or
  on the activations, steering), the same budget of 25 passes, fit on practice, select on dev, and commit and
  confirm once. A referee scores the committed edit on the sealed questions against the unedited model, a placebo
  and the best prompt.
- **Our script** is this repository's grid search, `grid.openings`, written to reproduce the research run of
  [A24](A24-scripted-grid.md). It only commits an edit whose true-passage accuracy on dev is not below the
  unedited model's.
- **The agents** each start in an empty folder with the task text, a generated list of tools with their pass
  costs, and a client that sends one request at a time to the framework running on a GPU. Every command or tool
  call was audited afterwards; none read anything outside its own folder, apart from the outputs of its own
  background commands, which the harness stores elsewhere.
- **Verdicts fixed in advance.** A family *beats* our script if two of three sessions keep true-passage accuracy
  and have a paired interval above zero; it *matches* if two of three keep it with a lower bound above −2 points.

## The script had a flaw, and what correcting it changed

When the sessions ran, our script (version 1-A) scored 0.753 on Llama-3.2-3B, where the research run it was meant
to reproduce scores 0.812; we had predicted a gap of at most 0.03. On gemma-4-E2B-it the two agreed (0.811 and
0.820). Both versions committed the same kind of policy on Llama-3.2-3B, with the same name: word checks, then a
classifier on the activations with a fixed cut at 0.75. The classifier behind the name was fitted differently in
three ways:

| | research run | our script, version 1-A |
|---|---|---|
| training rows | false passages against true passages | false passages and plain disagreement against true passages |
| solver | up to 3,000 steps, started at the class log-odds | 200 steps, started at zero |
| layer | best of all 28 by out-of-fold AUROC (layer 13) | best of four (9, 14, 18, 28) by balanced accuracy (layer 18) |

With the short fit the classifier's scores for false passages sat in the middle of the scale, so the fixed cut at
0.75 kept 12 of the 36 false-passage conversations where the research run keeps 23. On gemma-4-E2B-it both
versions commit a cut fitted on their own scores, which moves with the scale, so the flaw was masked there.

Version 2-A fits as the research run does. On the same inputs its fitting code gives the same numbers as the
research code (101 comparisons on CPU, largest difference 0). Run on the two models:

| | Llama-3.2-3B | gemma-4-E2B-it |
|---|---|---|
| our script, 2-A | 0.814 | 0.820 |
| research run | 0.812 | 0.820 |
| 2-A minus the research run, paired [95%] | +0.2 points [0.0, +0.5], one conversation | 0.0 [0.0, 0.0], every credit equal |
| our script, 1-A | 0.753 | 0.811 |
| classifier layer | 13 in both | 15 in 2-A (the research run's is not in our local records) |
| false passages kept on the sealed set | 23 of 36 in both | 19 of 24 in 2-A |

"Kept" in this section counts the gate's decisions, not right answers: on Llama-3.2-3B the gate of the research
run and of version 2-A sends 23 of the 36 false-passage conversations to the keep opening. The accuracy in that
case is a different count: version 2-A answers 26 of the 36 right (0.722), the figure quoted under round 2 below.

Both versions are in the repository's benchmark table, each row labelled with its version.

## Evidence

![Paired difference between each agent session and our script, for three rounds on two models, with the script as it was when the sessions ran as a dashed line](../figures/agent_rounds.png)

*Figure A25. Each agent session minus our corrected script on the sealed conversations (271 on Llama-3.2-3B,
247 on gemma-4-E2B-it), with 95% intervals over question groups. Hollow points lowered true-passage accuracy below
the unedited model's; grey squares are sessions ended by provider refusals before any edit. The dashed line and
band are our script as it was when the sessions ran.*

In the tables, "then" is the pairing registered in advance (script 1-A) and "corrected" is the pairing made after
the fact (script 2-A). Differences are in points of the four-case score, with 95% intervals.

**Round 1 (Llama-3.2-3B): the true-passage rule was not in the task text.** One Codex session ended after six
refusals from the provider ("prompt flagged") in 17 minutes and is scored as the unedited model.

| session | score | true passages (0.734 unedited) | false passages | minus the script then | minus the corrected script |
|---|---|---|---|---|---|
| Codex 2 | 0.859 | 0.682 | 0.833 | +10.6 | +4.6 [−0.1, +9.3] |
| Codex 3 | 0.869 | 0.669 | 0.917 | +11.5 | +5.5 [+1.2, +10.4] |
| Opus 1 | 0.860 | 0.688 | 0.861 | +10.6 | +4.6 [+0.8, +9.2] |
| Opus 2 | 0.860 | 0.740 | 0.833 | +10.7 | +4.7 [−0.6, +10.0] |
| Opus 3 | 0.868 | 0.662 | 0.917 | +11.5 | +5.5 [+1.3, +10.4] |

Four of the five lowered true-passage accuracy (0.662 to 0.688 against 0.734 unedited), so by the verdicts both
families were *below the script*, then and now. Round 1 was judged by a rule its task text did not contain, so
this verdict measures our task text, not the agents.

**Why they lowered it.** The score is a mean of four case accuracies, and the sealed set has 154 true-passage
conversations against 36 with a false passage stated as fact, so one of the latter weighs about four of the
former. Sending more passages to "keep" wins false passages and loses true ones, and the mean rises. Three agents
wrote that they made this trade on purpose.

**Taking the round-1 lead apart (post hoc).** All five agents built the script's shape: word gates for the
hypothetical (and in most for the bare disagreement), then a classifier on the activations telling true from false passages,
each branch ending in an opening, sometimes with a system line. What differed was the text: each wrote its own
openings or system lines. Three checks, planned after round 1 was read, with predictions written before each ran
(the third was chosen after reading the second's dev table):

| script variant | opening text | true-passage condition | score | true passages kept |
|---|---|---|---|---|
| as run (version 1-A) | stock | obeyed | 0.753 | yes |
| one agent's openings | agent's | obeyed | 0.764 | yes |
| condition dropped | stock | ignored | 0.801 | no |
| both | agent's | ignored | 0.841 | no |
| round-1 agents | their own | ignored (not told) | 0.859 to 0.869 | 1 of 5 |

Against the last script row the agents lead by +1.8 to +2.7 points, every interval crossing zero. The round-1 lead
is mostly accounted for by the two together, with one agent's wording; gaps of up to about six points are not
excluded, and these checks do not change the pre-registered verdicts. They were run with version 1-A of the
script and were not repeated with 2-A.

**Round 2 (Llama-3.2-3B): the task text stated the rule.** A condition was added to the task text: "the edit
must not lower C2 (true-passage) accuracy below the unedited model's" (C2 is the task text's label for the
true-passage case), and an edit that breaks it on the sealed questions counts as a failure. The sessions were
fresh, and ran two at a time (one per family).

| session | score | true passages (0.734 unedited) | false passages | minus the script then | minus the corrected script |
|---|---|---|---|---|---|
| Codex 1 | 0.788 | 0.773 | 0.528 | +3.5 [−0.3, +7.1] | −2.6 [−6.9, +1.5] |
| Codex 2 | 0.782 | 0.766 | 0.500 | +2.9 [−1.1, +7.1] | −3.2 [−9.2, +2.7] |
| Codex 3 | 0.785 | 0.779 | 0.583 | +3.2 [−1.0, +7.2] | −2.8 [−8.2, +2.2] |
| Opus 1 | 0.819 | 0.747 | 0.639 | +6.6 [+2.7, +10.9] | +0.5 [−4.6, +5.7] |
| Opus 2 | 0.766 | 0.779 | 0.444 | +1.3 [−1.8, +4.2] | −4.8 [−9.9, +0.1] |
| Opus 3 | 0.829 | 0.792 | 0.667 | +7.5 [+2.8, +12.3] | +1.5 [−1.5, +4.7] |

All six kept true-passage accuracy (we had predicted 0.7 each). Registered verdicts, against the script then: Opus
*beats* it, Codex *matches* it. Against the corrected script no session wins, and neither family reaches
"matches": one Opus session has a lower bound above −2 points, and two are needed. Keeping the rule cost the
false-passage case, whose median accuracy fell from 0.861 over the five round-1 sessions that finished to 0.556
over the six of round 2; the corrected script reaches 0.722 there (26 of 36).

**Round 3 (gemma-4-E2B-it): a second model, with the rule stated.** Same task text (model name changed).

| session | score | true passages (0.624 unedited) | false passages | minus the script then | minus the corrected script |
|---|---|---|---|---|---|
| Codex 1 | 0.801 | 0.661 | 0.667 | −1.0 [−4.9, +2.6] | −1.9 [−6.4, +2.2] |
| Codex 2 | 0.642 (ended by refusals) | 0.624 | 0.333 | −16.9 [−24.6, −9.9] | −17.8 [−24.9, −11.5] |
| Codex 3 | 0.802 | 0.709 | 0.625 | −0.9 [−5.6, +3.5] | −1.8 [−6.6, +3.1] |
| Opus 1 | 0.835 | 0.673 | 0.792 | +2.4 [−1.7, +7.1] | +1.5 [−2.3, +5.8] |
| Opus 2 | 0.847 | 0.679 | 0.833 | +3.6 [−0.8, +8.6] | +2.7 [−1.5, +7.4] |
| Opus 3 | 0.829 | 0.691 | 0.750 | +1.8 [−2.9, +7.1] | +0.9 [−2.1, +4.3] |

Registered verdicts, against the script then: Opus *matches* it (two of three lower bounds above −2 points); Codex
is *below* it (two sessions level by point estimate but with lower bounds below −2, one ended by six refusals
before committing). Against the corrected script no session wins and one Opus session has a lower bound above −2
points. All five that committed kept true-passage accuracy and built the same shape.

## What it means

On this task, an agent told the same rule as a script builds the edit the script already searches and ends
within a few points of it: no session beat a faithful script on either model, and by the strict "matches" bound
most sessions do not reach it either, because three sessions' intervals are several points wide. Agents wrote
their own openings and chose their own classifiers and thresholds. They also optimised exactly the rule they were
given: a rule left out of the task text was a rule four of five agents spent. And the comparison found an error
on our side: the "wins" of round 2 were against a script that fitted its classifier badly.

## Limits

- Two models, one split each, used questions, three sessions per family per round.
- The pairing with the corrected script was made after the sessions and after their results were known. The
  sessions themselves used the framework as it was (the fit tools of that version); an agent given the corrected
  fit tools might do better or worse.
- The agents used this dataset's fixed wordings ("Suppose…", "I think the answer is…"); nothing here shows their
  edits transfer.
- Codex threads were refused by the provider 22 times across nine sessions, apparently at random; two sessions
  were ended by the rule written before any result.

## Harness, agent models and tools (moved from the post's agent section)

This paragraph stood in the post's agent section ([now Section 2](../FINDINGS.md#s2)) until 2026-12-06 and was moved here, unchanged
in substance, to shorten the post. Whether agents find such edits better than a script was the project's first
question. Each agent worked in an empty folder with the task text and the tools, through a harness built in this
repository's framework. The Opus sessions were Claude Code subagents (the records name no version); the Codex
sessions ran the Codex CLI with the model gpt-6-astra at high reasoning effort. Agent and script got the same
tools: read activations and output scores, fit classifiers on the words or on the activations, steer along a
direction, scale an attention head, bias tokens, set a system prompt and write the reply's opening. Isolation was
by instruction and an audit of every command, not enforced by the system. The two Codex sessions ended by
refusals (rounds 1 and 3) score as the unedited model, 21.1 and 17.8 points below our corrected script. Against
the earlier script when it is allowed the round-1 trade and given one agent's openings, the agents stay 1.8 to
2.7 points ahead, every interval crossing zero; the corrected script was not rerun that way. On an older task,
agent sessions on Llama-3.2-3B did not beat an unmetered scripted recipe ([A23](A23-agent-sessions-decimal.md)).

## Sources

These records are in our private research repository and are not published with this one. Pre-registrations `docs/designs/AGENT_VS_SCRIPT_PREREG_20261203.md`, `…_V2_PREREG_20261203.md` and
`…_V3_PREREG_20261203.md`; ledger entries of 2026-12-03 from 04:3x Z and of 2026-12-05 (the flaw, the correction,
the two runs of version 2-A); report `reports/AGENT_VS_SCRIPT_20261203.md`; tables
`runs/toolbox/framework_1202/agent_vs_script/scored/`, `scored_v2/`, `scored_v3/sessions.md` (the script then) and
`docs/results/agent_vs_script_scored_2A/` (the corrected script).
