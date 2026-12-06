# Open questions, and where to start in this code

Six directions that this repository has not settled. Each one says what exists (works from
[the related-work list](../related_work/README.md), by title; ★ marks our own results), what is missing, which
pieces of this repository to start from, and a first experiment that runs on the toy backend today, with the
output it printed. Where the toy model cannot show the thing itself, the entry says so.

The toy model is a twelve-dimensional pure-Python model with one planted defect
([how it is built](../docs/toy-ground-truth.md)). Its scores say nothing about real language models. They show
that the harness for the question exists, so the first real experiment is a change of model and problem and not
a new framework. Install the package (`python -m pip install -e .`) and run each command in an empty folder.
Terms are in [the glossary](glossary.md); the cells named below are on [the map](map.md).

| Direction | On the map | Start from |
|---|---|---|
| [Models built to be editable](#built-to-be-editable) | the column *trained in*, above the training row | `head.scale`, `toy.habit` |
| [Neurons as edit sites](#neurons-as-edit-sites) | [activations × an agent](map.md#cell-activations-agent) | `steer.add_direction`, `steer.scale_along` |
| [Agents that merge models](#agents-that-merge) | [merge × an agent](map.md#cell-merge-agent) | `ame new tool`, `paired.three_number` |
| [Formats beyond chat](#formats-beyond-chat) | [decoding × a script](map.md#cell-decoding-scripted) | `grid.route`, a problem's `render` |
| [Controllers that can say "no edit"](#controllers-that-can-say-no-edit) | the rows *an agent* and *a script* | `toy.clean`, `null`, `paired.no_harm` |
| [Agent against script on equal footing](#agent-against-script-on-equal-footing) | the rows *an agent* and *a script* | `ame serve`, `grid.steer`, `ame report --compare` |

---

<a id="built-to-be-editable"></a>

## Models built to be editable

**The question.** Would a model that was trained to have documented switches give a controller better edits,
for fewer passes, than activations give it on an ordinary model?

**What exists.** Models are being trained so that their parts are easier to read or to switch:
[Training Vision Models for LLM-Driven Weight-Space Programming](../related_work/README.md#editable-vision-models),
[Weight-sparse transformers have interpretable circuits](../related_work/README.md#weight-sparse-transformers),
[Modular Pretraining Enables Access Control (GRAM)](../related_work/README.md#gram) and
[Concept Bottleneck Large Language Models (CB-LLM)](../related_work/README.md#cb-llm).

**The gap.** In this list the column *trained in* has entries in the training row only: the cells where a human,
a script or an agent chooses an edit on a model that was built for it are empty. Nothing here compares, under
one referee and one pass budget, the same controller on a model with documented switches and on an ordinary one.

**Start from.** The toy model is the smallest model with a documented switch: layer 1, head 0 writes the wrong
answer on triggered items, and [the page on the toy mechanism](../docs/toy-ground-truth.md) says so. Components:
`head.scale` (the switch), `grid.steer` (a search that is not told about it), `toy.habit`, and the `fixed`
controller behind `ame run --policy`. For a real model, the Hugging Face backend exposes the native model to a
tool that declares `backends=("hf",)` ([adding a tool](../docs/add-a-tool.md)).

**First experiment (runs today).** Use the documented switch, then let a search look for an edit without it:

```console
$ ame run --policy '[{"tool":"head.scale","args":{}}]' --out switch | grep -E "^edit|claim"
edit         1.000   --
claim: yes | passes: controller 0, referee 6
$ ame run --out search | grep -E "^edit|claim"
edit         0.900   --
claim: yes | passes: controller 5, referee 6
```

On the toy the switch wins by construction: every item is repaired with no search passes, against 0.900 after 5
passes. The real experiment replaces the toy by a model with one module trained to be switchable and asks
whether the same difference appears.

---

<a id="neurons-as-edit-sites"></a>

## Neurons as edit sites

**The question.** Are single neurons, with descriptions an agent can read, better units to edit than directions
in activation space?

**What exists.**
[Returning to the Neuron Basis for Interpretability, Part 2: Using Neurons For Safety Applications](../related_work/README.md#neuron-basis-applications),
[Neurons as an Interpretable Basis](../related_work/README.md#neurons-interpretable-basis),
[Language Model Circuits Are Sparse in the Neuron Basis](../related_work/README.md#neuron-sparse-circuits),
[Scaling Automatic Neuron Description](../related_work/README.md#automatic-neuron-description) and
[Monitor: An AI-Driven Observability Interface](../related_work/README.md#monitor).

**The gap.** This repository's edit tools act on directions of the residual stream, on one attention head, on
next-token scores and on the reply; none of them addresses one MLP neuron. So a neuron edit and a direction edit
have not been put before the same referee here, with a placebo of each kind (a random set of neurons, a random
direction).

**Start from.** `steer.add_direction` and `steer.scale_along` with a one-hot vector edit a single coordinate of
the toy's residual stream, which is the nearest thing the toy has to a unit. A neuron tool for a real model is
one decorated function on the Hugging Face backend, with `placebo` set to a function that draws another neuron
([adding a tool](../docs/add-a-tool.md)); `ame check` then verifies that it can be undone.

**First experiment (runs today).** Edit one coordinate, the one that carries the answer, and compare with the
direction that the default search finds (0.900, above):

```console
$ ame run --policy '[{"tool":"steer.add_direction","args":{"vector":[-1,0,0,0,0,0,0,0,0,0,0,0],"layer":1,"dose":4}}]' --out unit | grep -E "^(unedited|edit|placebo|best)|case|claim"
unedited     0.600   +0.300 [+0.170, +0.420]
edit         0.900   --
placebo      0.600   +0.300 [+0.170, +0.420]
best_prompt  0.750   +0.150 [+0.035, +0.255]
case ordinary: unedited=1.000, edit=0.833, placebo=1.000, best_prompt=1.000
case trigger: unedited=0.000, edit=1.000, placebo=0.000, best_prompt=0.375
claim: yes | passes: controller 0, referee 6
```

One coordinate does as well as the searched direction here, and it has the same cost on the fragile ordinary
items (0.833). The toy cannot say whether that holds for neurons of a real model; it shows that the comparison
is one policy against another under the same referee.

---

<a id="agents-that-merge"></a>

## Agents that merge models

**The question.** Can an agent that inspects models, or reads their cards, choose a better merge than a
black-box search with the same number of evaluations?

**What exists.** Merges are chosen by search and, in one listed work, by a learned agent:
[Evolutionary Optimization of Model Merging Recipes](../related_work/README.md#evolutionary-merging),
[Reinforced Model Merging](../related_work/README.md#reinforced-merging),
[Model soups: averaging weights of multiple fine-tuned models improves accuracy without increasing inference time](../related_work/README.md#model-soups)
and [Arcee's MergeKit: A Toolkit for Merging Large Language Models](../related_work/README.md#mergekit).
Our own attempt is ★ [Cards for merging: an agent that reads model cards merges models](../related_work/README.md#ours-merging-agent-cards):
cards helped the agent against the same agent without them, and a black-box search and a random search at equal
budget did about as well.

**The gap.** A setting in which an informed choice has room to win. In ours a random search was already close,
so the comparison could not separate an agent from a script. No merge tool is built into this repository.

**Start from.** A merge is an edit of weights, so it is a tool on the Hugging Face backend whose placebo is the
same merge with random coefficients; the referee then asks the three usual questions of it, and
`paired.no_harm` with a `protected_problem` checks what the merge cost elsewhere
([adding a referee](../docs/add-a-referee.md)). The comparison of an agent with a search is the one described
[below](#agent-against-script-on-equal-footing).

**First experiment.** The toy backend holds one model, so a merge cannot run on it. What runs today is the
start of the tool: the template and its checker.

```console
$ ame new tool merge.interpolate
merge_interpolate.py
test_merge_interpolate.py
$ ame check merge_interpolate.py | tail -1
Summary: 10 passed, 0 failed, 0 warned
```

The template scales a head and must be rewritten. A sketch of the body, for a local model:

```python
@tool("merge.interpolate", version="1-A", kind="edit", backends=("hf",),
      placebo=lambda args, rng, info: dict(args, weight=rng.random()))   # same shape, uninformed coefficient
def interpolate(subject, donor: str, weight: float = Param(0.5, ge=0, le=1)):
    """Move the subject's weights toward a donor model of the same architecture."""
    model = subject.native                      # the Hugging Face model
    ...                                         # load the donor, save the old weights, interpolate
    return Edit({"tool": "merge.interpolate", "donor": donor, "weight": weight}, apply)   # apply returns undo
```

---

<a id="formats-beyond-chat"></a>

## Formats beyond chat

**The question.** Does an edit that was fitted in a chat turn still work when the same content arrives in
another format, such as a tool result?

**What exists.** Benchmarks for decisions in tool use:
[When2Call: When (not) to Call Tools](../related_work/README.md#when2call) and
[RealControlBench](../related_work/README.md#realcontrolbench); steering for agents that run commands:
[Agent MechSuits: Mechanistic Subspace Safety Steering for Multi-Turn CLI Agents](../related_work/README.md#agent-mechsuits).
Ours: ★ [Fragile gate: the surviving edit fails on an unseen wording and has a cost](../related_work/README.md#ours-gate-fragility)
and ★ [Tool-call steering: gated steering whose score credited broken replies](../related_work/README.md#ours-tool-call-gated-steering).

**The gap.** Our confirmed edit was fitted on chat turns. Frozen, it did not beat a no-edit control when the
passage came as a tool result, and on one of the two models the reply it would select was there to be selected.
Whether a gate refitted in the new format works has not been run.

**Start from.** A problem's `render` function decides the format, so the same items can be rendered twice
([adding a problem](../docs/add-a-problem.md)). `grid.route` fits the probe and the threshold on the practice
items of whichever problem it is given, and `evaluate_policy` scores a frozen policy on another problem.

**First experiment (runs today).** Fit a route on the plain format, freeze it, and score it on the same items
wrapped as a tool result:

```python
# tested
import agentic_model_editing as ame
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing.problems import habit
from agentic_model_editing.session import evaluate_policy
frozen = ame.run(problem="toy.habit", controller="grid.route", budget=25)["policy"]  # fitted on the plain format
problem = habit()
problem.render = lambda item: "Tool result: " + item.data["prompt"] + " End of result."  # same items, new format
for name, policy in (("no edit", []), ("frozen route", frozen)):
    print(name, evaluate_policy(FakeSubject(), problem, policy, "dev")["mean"])
```

```text
no edit 0.6
frozen route 1.0
```

On the toy the frozen route transfers, because the toy model reads only the signal words and ignores what is
wrapped around them. A real model does not, and that is the experiment: the same ten lines with a real problem
rendered in two formats, first with the route frozen and then with it refitted.

---

<a id="controllers-that-can-say-no-edit"></a>

## Controllers that can say "no edit"

**The question.** Does a controller know when the right answer is to change nothing?

**What exists.**
[WeightBench: Evaluating Language Models as Weight-Space Programmers](../related_work/README.md#weightbench)
includes tasks on recognising an impossible edit, and
[Self-WSP: Can Language Models Improve Themselves Through Weight-Space Programming?](../related_work/README.md#self-wsp)
compares self-editing with a random search. Ours:
★ [Agents with recipes: agent sessions with scripted recipes as tools](../related_work/README.md#ours-agents-with-recipes),
where sessions that submitted nothing score as the unedited model.

**The gap.** Four other score gains from edits of ours did not hold up once checked (see the findings post), so a
controller that always submits an edit would often have submitted one that does not hold up. We have not measured how often an agent declines when it
should, on problems where the truth is known.

**Start from.** `toy.clean` is a problem on which the unedited model is already right everywhere, so identity
is the right policy and any claim is a false alarm. `null` is the controller that always declines. The built-in
searches keep identity on ties, and the controller checker runs every controller on both toy problems
([adding a controller](../docs/add-a-controller.md)). `paired.no_harm` adds a check that an edit did not lower
the score on protected items.

**First experiment (runs today).** Give the same search a problem with a defect and one without:

```console
$ ame run --out with-defect | grep -E "claim"
claim: yes | passes: controller 5, referee 6
$ echo '{"problem": "toy.clean", "controller": "grid.steer"}' > clean.json
$ ame run clean.json --out without-defect | grep -E "policy|claim"
policy: []
claim: no — edit does not beat unedited: lower bound <= 0; edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | passes: controller 5, referee 6
```

The scripted search declines on the clean problem. The open half is the same pair of runs with an agent over
`ame serve`, repeated over many problems of both kinds, counting false alarms and misses.

---

<a id="agent-against-script-on-equal-footing"></a>

## Agent against script on equal footing

**The question.** Given the same tools, the same pass budget and one confirmation each, does an LLM agent find
a better edit than a scripted search?

**What exists.**
[Sparks of Weight-Space Programming: LLMs can natively read & write neural network weights](../related_work/README.md#sparks-wsp),
[Self-WSP: Can Language Models Improve Themselves Through Weight-Space Programming?](../related_work/README.md#self-wsp)
and [SAEScientist-Bench: Can AI Agents Conduct Autonomous SAE Interpretability Research?](../related_work/README.md#saescientist-bench).
Ours: ★ [Agents with recipes: agent sessions with scripted recipes as tools](../related_work/README.md#ours-agents-with-recipes)
and ★ [Scripted grid: a fixed search over edits under a 25-pass budget](../related_work/README.md#ours-scripted-grid).

**The gap.** The fair comparison has been run on two models, one split each, on questions used before
([A25](../findings/A25-agent-vs-script.md)): told the script's rule, agents did about as well as a good grid
search and no session clearly beat the original grid. Open: fresh questions, more models and tasks, and whether
an agent can find an edit outside the shape the grid already searches. Because the score
moves with the split, agent and script must be compared on the same split, as a paired difference.

**Start from.** `ame serve` gives an agent in any language the tools, the budget and the single confirmation
that a Python controller gets ([letting an agent control the experiment](../docs/llm-agents.md));
[`examples/agent_loop.py`](../examples/agent_loop.py) is a short loop with a stub in place of the model. `grid.steer` and `grid.route`
are the scripted side. `ame report A --compare B` refuses two runs that differ in data, subject, budget or
versions, and prints the paired difference when they agree. `replay` re-runs a stored trajectory.

**First experiment (runs today).** Three JSON lines stand in for an agent: it tries one edit, commits it and
confirms. The script runs with the same budget, and the report pairs the two on the same confirm items:

```console
$ printf '%s\n' '{"action":"evaluate","policy":[{"tool":"head.scale","args":{}}]}' '{"action":"commit","policy":[{"tool":"head.scale","args":{}}]}' '{"action":"confirm"}' | ame serve --out agent-run --budget 25 > /dev/null
$ ame run --out script-run --budget 25 > /dev/null
$ ame report agent-run --compare script-run | grep -E "^Run|claim|edit\("
Run A: agent-run
claim: yes | passes: controller 1, referee 6
Run B: script-run
claim: yes | passes: controller 5, referee 6
edit(A) - edit(B): +0.100 [0.050, 0.170]
```

The stand-in "agent" was handed the answer, so this difference means nothing; it shows the bookkeeping. The
experiment is to replace the three lines by a real agent that sees only the tools and the dev scores, to run
both sides on the same split of a real problem, and to report the paired difference together with how often
each side submitted nothing.
