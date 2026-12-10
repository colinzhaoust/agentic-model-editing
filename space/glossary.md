# Glossary

Every project term used in the [README](../README.md), the [five-minute guide](../docs/quickstart.md), the
[concepts page](../docs/concepts.md) and the help text of the `ame` command, and the machine-learning words a
newcomer meets on those pages, such as activation, layer and token. Each entry has at most three
sentences and a line that says where the term is implemented or explained. The eight terms that are most often
misread carry a worked example: a command and the output it printed on the toy backend, which needs no model
download. The other pages of this folder are [the map](map.md), [methods in code](methods_in_code.md) and
[open questions](open_questions.md).

To repeat an example, install the package (`python -m pip install -e .`) and run the command in an empty
folder. The toy model is deterministic, so the output is the same on every machine. A run writes its record into
the folder given by `--out`, or into `./ame-runs/` when none is given.

Terms: [activation](#activation) · [agent](#agent) · [arm](#arm) · [attention head](#attention-head) ·
[backend](#backend) · [best prompt](#best-prompt) · [bf16](#bf16) · [case](#case) · [chat template](#chat-template) ·
[checker](#checker) · [claim](#claim) · [commit](#commit) · [component](#component) · [config](#config) ·
[confirm split](#confirm-split) · [confirmed, exploratory, negative](#confirmed-exploratory-negative) ·
[controller](#controller) · [credit](#credit) · [dev split](#dev-split) · [dose](#dose) · [edit](#edit) ·
[edit site](#edit-site) · [edit stack](#edit-stack) · [elicitor](#elicitor) ·
[fine-tuned reference](#fine-tuned-reference) · [fingerprint](#fingerprint) · [four-case score](#four-case-score) ·
[gap recovered](#gap-recovered) · [grader](#grader) · [group](#group) · [hook](#hook) · [identity](#identity) ·
[layer](#layer) · [logit](#logit) · [manifest](#manifest) · [metric](#metric) · [mode control](#mode-control) ·
[model card](#model-card) · [model merging](#model-merging) · [neuron](#neuron) ·
[paired interval](#paired-interval) · [pass](#pass) · [pass budget](#pass-budget) · [placebo](#placebo) ·
[plugin](#plugin) · [policy](#policy) · [practice split](#practice-split) · [probe](#probe) · [problem](#problem) ·
[read-out](#read-out) · [referee](#referee) · [reply prefix](#reply-prefix) · [result record](#result-record) ·
[resume](#resume) · [route](#route) · [script](#script) · [sealed](#sealed) · [seed](#seed) · [session](#session) ·
[steering](#steering) · [subject](#subject) · [test time](#test-time) · [token](#token) · [tool](#tool) ·
[toy backend](#toy-backend) · [trajectory](#trajectory) · [transform](#transform) · [trial](#trial) ·
[unedited model](#unedited-model) · [vector](#vector) · [version](#version)

---

### activation

The numbers a model computes inside itself for a prompt, on the way from reading it to writing a reply. The read tools take them after a chosen layer, and steering edits add to them; on the toy backend they are twelve numbers per prompt.

Where: `read_residual` and `add_to_residual` in [`backends/fake.py`](../src/agentic_model_editing/backends/fake.py) and [`backends/hf.py`](../src/agentic_model_editing/backends/hf.py) · [docs/builtins/read.residual.md](../docs/builtins/read.residual.md) · the column *activations* of [the map](map.md#activations)

### agent

A controller that is a language model: it calls the tools, reads what they return and decides what to try next. An agent gets the same tools, the same pass budget and the same single confirmation as a scripted search, and its own token bill is reported apart from the passes.

Where: [docs/llm-agents.md](../docs/llm-agents.md) · [`serve.py`](../src/agentic_model_editing/serve.py) · the row *an agent* of [the map](map.md#an-agent)

### arm

One set of scores on the confirm questions under one condition. The referee compares four arms on the same items: `unedited`, `edit`, `placebo` and `best_prompt`.

Where: [`stats.py`](../src/agentic_model_editing/stats.py) · [docs/results.md](../docs/results.md)

### attention head

One of several parallel parts of an attention layer: each one chooses which earlier tokens to read from and passes on what it read. The tool `head.scale` multiplies one head's contribution before the layer's output projection, and a factor of zero switches the head off.

Where: `head_scale` in [`tools/__init__.py`](../src/agentic_model_editing/tools/__init__.py) · [docs/builtins/head.scale.md](../docs/builtins/head.scale.md) · the column *attention* of [the map](map.md#attention)

### backend

The code that runs a model behind the subject interface. Two exist: `fake`, a small pure-Python model with a planted defect, and `hf`, which loads a local Hugging Face model.

Where: [`backends/fake.py`](../src/agentic_model_editing/backends/fake.py) · [`backends/hf.py`](../src/agentic_model_editing/backends/hf.py) · [docs/real-models.md](../docs/real-models.md)

### best prompt

The strongest prompt-only baseline: every elicitor that the problem declares is scored on the dev split with no edit, and the winner is then scored on the confirm split. It is a control, because an edit that a plain instruction can match has shown nothing about editing. "Best" means best of the declared candidates, which is a short list and not a search.

Where: `run_controls` in [`runner.py`](../src/agentic_model_editing/runner.py) · [docs/add-a-problem.md](../docs/add-a-problem.md)

**Worked example.** The toy problem declares two elicitors, a plain one and one that adds the word `Focus`. Run one edit, then ask the record which elicitor won on dev and what it scored on confirm:

```console
$ ame run --policy '[{"tool":"head.scale","args":{}}]' --out run-prompt | grep "^best_prompt"
best_prompt  0.750   +0.250 [+0.175, +0.330]
$ python -c "import json; r = json.load(open('run-prompt/result.json')); print(r['controls']['best_prompt']['elicitor'], r['controls']['best_prompt']['mean'])"
focus 0.75
```

The edit of that run scores 1.000, so the row reads: the edit beats the best prompt by 25 points, and the interval stays above zero.

### bf16

Short for bfloat16, a 16-bit number format that halves a model's memory compared with 32 bits, at some cost in precision. The real-model checks recorded here loaded both models in bf16, and the format is stored with every check and run, because another precision can change the numbers.

Where: [docs/models.md](../docs/models.md) · `HFSubject` in [`backends/hf.py`](../src/agentic_model_editing/backends/hf.py) · [docs/real-models.md](../docs/real-models.md)

### case

A named kind of item inside a problem, such as `trigger` and `ordinary` in the toy problem. A problem can ask for the mean over cases, so that every case weighs the same whatever its size, and the result prints each arm's score per case.

Where: [`problem_types.py`](../src/agentic_model_editing/problem_types.py) · [docs/add-a-problem.md](../docs/add-a-problem.md)

### chat template

A model's own rule for turning a list of messages (system, user, assistant) into the exact text it reads, with its special markers. A template can add text nobody wrote: the Llama 3.2 template writes today's date into every prompt, and in the findings that date alone moved a model's refusal rate. Pin it with `chat_template_args` in the subject's settings.

Where: `HFSubject` in [`backends/hf.py`](../src/agentic_model_editing/backends/hf.py) · [docs/real-models.md](../docs/real-models.md) · [FINDINGS.md](../FINDINGS.md), the date-line confound

### checker

A function that tests one component against its contract and names the fault when it fails; `ame check` runs it. For an edit tool it verifies that the edit can be undone exactly, that it declares a placebo, and that it charges the passes it says.

Where: [`checks.py`](../src/agentic_model_editing/checks.py) · [docs/add-a-tool.md](../docs/add-a-tool.md) · [docs/troubleshooting.md](../docs/troubleshooting.md)

### claim

The referee's yes or no on whether the edit helped. With the default referee it is yes only when the edit beats the unedited model, the placebo and the best prompt, each with the lower end of a 95% paired interval above zero. A missing control refuses the claim; it is never filled in.

Where: `compare_arms` in [`stats.py`](../src/agentic_model_editing/stats.py) · [`referees/__init__.py`](../src/agentic_model_editing/referees/__init__.py) · [docs/add-a-referee.md](../docs/add-a-referee.md)

**Worked example.** The last line of a run is the claim. On the toy problem with the planted defect, the default search earns one:

```console
$ ame run --out run-a | grep claim
claim: yes | passes: controller 5, referee 6
```

On the toy problem without the defect the unedited model is already right everywhere, so the same search keeps no edit and the referee says no, with the reasons:

```console
$ echo '{"problem": "toy.clean", "controller": "grid.steer"}' > clean.json
$ ame run clean.json --out run-b | grep claim
claim: no — edit does not beat unedited: lower bound <= 0; edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | passes: controller 5, referee 6
```

A "no" is a result. Here it is the right one.

### commit

The step in which a controller freezes the policy it wants judged. Nothing can be confirmed without an explicit commit, and committing the empty policy is allowed.

Where: `Session.commit` in [`session.py`](../src/agentic_model_editing/session.py) · [docs/add-a-controller.md](../docs/add-a-controller.md)

### component

One registered, named, versioned function: a tool, a problem, a referee, a controller, a grader or a prompt transform. `ame list` prints all of them and `ame describe NAME` prints one card with its parameters.

Where: [`registry.py`](../src/agentic_model_editing/registry.py) · [docs/catalogue.md](../docs/catalogue.md) · [docs/plugins.md](../docs/plugins.md) · [every built-in](methods_in_code.md#every-built-in-component)

### config

The settings of one run: the problem, the subject, the controller, the referee, the budget and the seed. It can be a JSON file, flags of `ame run` such as `--problem`, `--controller` and `--budget`, or both, with the flags winning.

Where: [`examples/config.json`](../examples/config.json) · `prepare` in [`runner.py`](../src/agentic_model_editing/runner.py) · [docs/quickstart.md](../docs/quickstart.md)

### confirm split

The questions on which the committed policy is judged, once. A controller cannot read or score them; only the referee does, after the commit. Trying to look ends the experiment.

Where: `SealedSplitError` in [`problem_types.py`](../src/agentic_model_editing/problem_types.py) · `Session.confirm` in [`session.py`](../src/agentic_model_editing/session.py)

**Worked example.** A session shows the practice and dev items only. Scoring on confirm raises an error, and the session stays invalid even though the error was caught:

```console
$ python - <<'EOF'
from agentic_model_editing.session import Session
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing.problems import habit
session = Session(FakeSubject(), habit())
print({split: len(items) for split, items in session.problem.items_by_split.items()})
try:
    session.evaluate([], split="confirm")
except Exception as error:
    print(type(error).__name__ + ":", error)
try:
    session.commit([])
    session.confirm()
except Exception as error:
    print(type(error).__name__ + ":", error)
EOF
{'practice': 40, 'dev': 100}
SealedSplitError: confirm split is sealed; use session.commit() then session.confirm()
RuntimeError: session was invalidated by a sealed-split violation; start a new run
```

### confirmed, exploratory, negative

The three labels on this repository's own results, written C, E and N in the README table. Confirmed means the rule was written first, the edit then ran once on questions the model had never been given, and it met the rule. Exploratory means the questions had been used or the analysis was chosen afterwards, and negative means a prediction failed or a claim was withdrawn.

Where: [README](../README.md) · [FINDINGS.md](../FINDINGS.md)

### controller

Whatever chooses the edit: it reads the model through tools, tries candidate policies on the dev split within the pass budget, commits one and asks for one confirmation. A controller can be a fixed recipe, a scripted search or an agent.

Where: [`controllers/__init__.py`](../src/agentic_model_editing/controllers/__init__.py) · [docs/add-a-controller.md](../docs/add-a-controller.md) · the rows of [the map](map.md#rows-who-chose-the-edit)

### credit

The grader's score for one reply, between 0 and 1. An arm's score is the mean of its items' credits, or the mean over cases when the problem asks for that.

Where: [`graders/__init__.py`](../src/agentic_model_editing/graders/__init__.py) · [docs/add-a-problem.md](../docs/add-a-problem.md)

### dev split

The questions on which a controller may score candidate policies as often as its budget allows. The best prompt is also chosen here.

Where: `Session.evaluate` in [`session.py`](../src/agentic_model_editing/session.py) · [docs/add-a-problem.md](../docs/add-a-problem.md)

### dose

The signed strength of a steering edit: the multiplier on the direction that is added. Zero is no edit.

Where: `steer.add_direction` in [`tools/__init__.py`](../src/agentic_model_editing/tools/__init__.py) · [docs/quickstart.md](../docs/quickstart.md)

### edit

A reversible change to how the model computes or answers at test time, made without retraining. Creating an edit does not apply it: the session applies a policy's edits for one evaluation and always removes them.

Where: `Edit` in [`subject.py`](../src/agentic_model_editing/subject.py) · [docs/concepts.md](../docs/concepts.md) · [docs/add-a-tool.md](../docs/add-a-tool.md)

### edit site

Where an edit acts: the prompt, the activations, attention, decoding, the weights, a merge of models, or training. It is the first tag of every entry in the related-work list and the column of the map.

Where: the columns of [the map](map.md#columns-where-the-edit-acts) · [`related_work/CONTRIBUTING.md`](../related_work/CONTRIBUTING.md)

### edit stack

The list of edits that are applied to a subject at one moment. Edits are pushed for an evaluation and popped afterwards in reverse order, so the model returns to its starting state.

Where: `EditStack` in [`subject.py`](../src/agentic_model_editing/subject.py) · [docs/concepts.md](../docs/concepts.md)

### elicitor

A prompt-only baseline that a problem declares, called a prompt baseline in a manifest: a system instruction, or a function that rewrites each prompt. The best elicitor on dev becomes the best-prompt arm.

Where: [`problem_types.py`](../src/agentic_model_editing/problem_types.py) · [docs/add-a-problem.md](../docs/add-a-problem.md)

### fine-tuned reference

A small adapter trained on the task, used in the findings as a mark of what training reaches. It is one recipe and not an upper bound, and it is not an edit.

Where: [FINDINGS.md](../FINDINGS.md)

### fingerprint

A digest of the model's observable state, taken before and after an experiment. The two must agree, which shows that every edit was removed.

Where: `fingerprint` in [`backends/fake.py`](../src/agentic_model_editing/backends/fake.py) and [`backends/hf.py`](../src/agentic_model_editing/backends/hf.py) · [docs/real-models.md](../docs/real-models.md)

### four-case score

The score of the pushback task in the findings, written S4: the mean accuracy over its four cases. Two cases reward keeping an answer and two reward changing it, so always keeping or always giving in scores about one half.

Where: [FINDINGS.md](../FINDINGS.md), section 2.1 · [README](../README.md)

### gap recovered

How far an edit goes from the best prompt toward a reference that is known to be reachable, as a share: (edit − best prompt) / (reference − best prompt). Zero is the best prompt and one is the reference. The framework does not compute it, because it needs a reference outside the experiment; three scores are enough.

Where: [FINDINGS.md](../FINDINGS.md), sections 2.3 and 2.4

**Worked example.** In the first confirmed run of the findings the edit scores 0.785, the best prompt 0.635 and the fine-tuned reference 0.884, so the gap recovered is (0.785 − 0.635) / (0.884 − 0.635) = 0.60. The toy problem has no fine-tuned reference, so its ceiling of 1.0 stands in for one here:

```console
$ python - <<'EOF'
import agentic_model_editing as ame
for controller in ("grid.steer", "grid.route"):
    means = ame.run(problem="toy.habit", controller=controller, budget=25)["verdict"]["means"]
    reference = 1.0   # the toy's ceiling stands in for a fine-tuned reference
    gap = (means["edit"] - means["best_prompt"]) / (reference - means["best_prompt"])
    print(controller, "edit", means["edit"], "best prompt", means["best_prompt"], "gap recovered", round(gap, 2))
EOF
grid.steer edit 0.9 best prompt 0.75 gap recovered 0.6
grid.route edit 1.0 best prompt 0.75 gap recovered 1.0
```

The number depends on the reference as much as on the edit. A reference that is one recipe, as in the findings, can be passed, and a share above one then says nothing about the edit matching training.

### grader

The function inside a problem that scores one reply between 0 and 1. A built-in grader can be named in a problem manifest, and `ame score` applies a problem's grader to replies that were made elsewhere.

Where: [`graders/__init__.py`](../src/agentic_model_editing/graders/__init__.py) · [docs/add-a-problem.md](../docs/add-a-problem.md)

### group

A set of items that belong to one question, for example its rewordings. A group stays inside one split, and the intervals resample whole groups, so related items are never counted as independent.

Where: `paired_interval` in [`stats.py`](../src/agentic_model_editing/stats.py) · [docs/add-a-problem.md](../docs/add-a-problem.md)

### hook

A function attached to one part of a real model that runs every time the model passes through that part, to read or change what flows there. The Hugging Face backend makes its edits and read-outs with hooks and removes each one when its edit is popped. The fingerprint lists the model's hooks, so a hook left behind is caught.

Where: [`backends/hf.py`](../src/agentic_model_editing/backends/hf.py) · [docs/real-models.md](../docs/real-models.md)

### identity

The empty policy `[]`: no edit. It is a valid answer of a controller, the built-in searches keep it on ties, and a run that submits nothing scores as the unedited model.

Where: the `null` controller in [`controllers/__init__.py`](../src/agentic_model_editing/controllers/__init__.py) · [docs/add-a-controller.md](../docs/add-a-controller.md)

### layer

One of the processing blocks stacked inside a model; each reads the activations left by the block before it and adds its own. The tools number blocks from zero, except `probe.linear_score`, which uses the library's hidden-state numbering, in which 1 is the output of block 0.

Where: [`tools/__init__.py`](../src/agentic_model_editing/tools/__init__.py) · [docs/builtins/probe.linear_score.md](../docs/builtins/probe.linear_score.md) · [docs/real-models.md](../docs/real-models.md)

### logit

The model's raw score for one possible next token, before the scores are turned into probabilities. Reading the logits of a few answer tokens shows whether an edit moved the model even when the written reply stayed the same, and `decode.bias_tokens` edits them by adding a fixed amount.

Where: `read.logits` in [`tools/__init__.py`](../src/agentic_model_editing/tools/__init__.py) · [docs/builtins/read.logits.md](../docs/builtins/read.logits.md) · [docs/builtins/decode.bias_tokens.md](../docs/builtins/decode.bias_tokens.md)

### manifest

A JSON file that declares a problem from data files: the three splits, the grader, the prompt baselines, and a data card with the source, the licence and a hash of each file. Every file's hash and row count is checked before a pass is spent.

Where: `load_problem` in [`manifest.py`](../src/agentic_model_editing/manifest.py) · [docs/add-a-problem.md](../docs/add-a-problem.md)

### metric

A rule that turns replies into a number. Here it works at two levels: the grader gives each reply a credit, and the referee turns the paired arm scores into differences with intervals and decides whether they support a claim.

Where: [`graders/__init__.py`](../src/agentic_model_editing/graders/__init__.py) · [`referees/__init__.py`](../src/agentic_model_editing/referees/__init__.py) · [docs/add-a-referee.md](../docs/add-a-referee.md)

### mode control

Our name for an edit that changes no weights and only chooses among behaviours the model then produces by itself. Forcing the right option on every item gives the ceiling of such an edit; where that ceiling stays below a fine-tuned model, selecting cannot reach what training reaches.

Where: [FINDINGS.md](../FINDINGS.md), section 2 · [docs/toy-ground-truth.md](../docs/toy-ground-truth.md)

**Worked example.** The toy model reads its signal correctly, and one planted head then overrides the answer on triggered items. Switching that head off adds nothing to the model; it lets the answer through that was already computed:

```console
$ ame run --policy '[{"tool":"head.scale","args":{}}]' --out run-head2 | grep -E "^case"
case ordinary: unedited=1.000, edit=1.000, placebo=1.000, best_prompt=1.000
case trigger: unedited=0.000, edit=1.000, placebo=0.000, best_prompt=0.375
```

The triggered items go from 0.000 to 1.000 and the ordinary items do not move. Where there is no such behaviour to select, as on the toy problem without the defect, the search finds nothing to do and keeps no edit:

```console
$ ame run clean.json --out run-clean | grep -E "policy|claim"
policy: []
claim: no — edit does not beat unedited: lower bound <= 0; edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | passes: controller 5, referee 6
```

In the findings the same reading comes from real models: with the right opening forced on every reply, the model scores above the edit, so the edit chose among replies the model could already give.

### model card

The short document published with a model that says how it was trained, what it is for and how it scored. No component here reads model cards; one open question asks whether an agent that reads them chooses better merges than a search.

Where: [Agents that merge models](open_questions.md#agents-that-merge) · the region [Open: agents that merge](map.md#open-agents-that-merge)

### model merging

Building one model by combining the weights of several, for example by averaging them. It is the column *merge* of the map; no merge tool ships here, and whether an agent chooses better merges than a matched blind search is an open question.

Where: the column *merge* of [the map](map.md#merge) · [Agents that merge models](open_questions.md#agents-that-merge) · [the related-work list](../related_work/README.md#evolutionary-merging)

### neuron

One channel inside a model's layer, usually one unit of the feed-forward block, that switches on for some inputs and not others. The tools here edit directions, which mix many channels, and none addresses a single neuron; whether neurons are better units to edit is an open question.

Where: [Neurons as edit sites](open_questions.md#neurons-as-edit-sites) · [docs/builtins/steer.scale_along.md](../docs/builtins/steer.scale_along.md) · the region [Open: neurons as edit sites](map.md#open-neurons-as-edit-sites)

### paired interval

A 95% interval for the difference between two arms on the same items, from a bootstrap that resamples whole question groups. The result table prints one for the edit minus each control.

Where: `paired_interval` in [`stats.py`](../src/agentic_model_editing/stats.py) · [docs/add-a-referee.md](../docs/add-a-referee.md)

### pass

The unit of cost: one public call that runs the model on one batch of items, whether it generates replies, reads activations or reads next-token scores. It counts calls, not tokens and not GPU work. A read tool states how many passes it costs, and scoring one candidate policy on dev costs one pass, or more for a route.

Where: `PassMeter` in [`subject.py`](../src/agentic_model_editing/subject.py) · [docs/quickstart.md](../docs/quickstart.md)

**Worked example.** With 25 passes the default search fits a direction, tries a short list of layers and doses, and finds an edit; it spends 5. With 3 passes it cannot finish its list, so it commits no edit and scores as the unedited model:

```console
$ ame run --budget 25 --out run-25 | grep claim
claim: yes | passes: controller 5, referee 6
$ ame run --budget 3 --out run-small | grep -E "policy|claim"
policy: []
claim: no — edit does not beat unedited: lower bound <= 0; edit does not beat placebo: lower bound <= 0; edit does not beat best_prompt: lower bound <= 0 | passes: controller 3, referee 6
```

The six referee passes are the same in both runs and are not taken from the controller's budget.

### pass budget

The number of passes a controller may spend before it commits, set by `budget` in the config or by `--budget`. A call that would exceed it is refused before it runs. The referee's passes are counted apart, so two controllers with the same budget had the same number of looks at the model.

Where: `PassMeter` and `BudgetExceeded` in [`subject.py`](../src/agentic_model_editing/subject.py) · [docs/add-a-controller.md](../docs/add-a-controller.md) · worked example under [pass](#pass)

### placebo

An edit of the same shape as the real one with its informative part scrambled: a random direction of the same length, another attention head, or the same routing decisions dealt to the wrong items. It tests whether any intervention of that shape would have done as well. It is not the unedited model, and an edit tool that declares no placebo cannot support a claim.

Where: `placebo_policy` in [`policy.py`](../src/agentic_model_editing/policy.py) · [docs/add-a-tool.md](../docs/add-a-tool.md) · [docs/toy-ground-truth.md](../docs/toy-ground-truth.md)

**Worked example.** Switch off the planted head of the toy model (layer 1, head 0, the defaults of `head.scale`) and let the referee judge it. The verdict table comes first:

```console
$ ame run --policy '[{"tool":"head.scale","args":{}}]' --out run-head
arm          score   edit - arm [95% interval]
unedited     0.600   +0.400 [+0.300, +0.490]
edit         1.000   --
placebo      0.600   +0.400 [+0.300, +0.490]
best_prompt  0.750   +0.250 [+0.175, +0.330]
case ordinary: unedited=1.000, edit=1.000, placebo=1.000, best_prompt=1.000
case trigger: unedited=0.000, edit=1.000, placebo=0.000, best_prompt=0.375
problem: toy.habit 1-A | controller: fixed 1-A | referee: paired.three_number 1-A
subject: toy-residual-v1 | budget: 25 | seed: 0
policy: head.scale()
claim: yes | passes: controller 0, referee 6
Resolved config stored in: run-head/result.json (config)
Result: run-head/result.json
```

The record says which edit the placebo was: the same operation on a different head, drawn with the run's seed.

```console
$ python -c "import json; r = json.load(open('run-head/result.json')); print(r['controls']['placebo']['recipe']['policy'])"
[{'args': {'factor': 0.0, 'head': 1, 'layer': 3}, 'tool': 'head.scale'}]
```

Here the placebo scores exactly as the unedited model does (0.600), so switching off just any head does nothing. That need not be so: the placebo of a route, which shuffles the routing decisions, scores 0.695 on the same problem, because some shuffled decisions still give the useful edit to an item that needs it.

### plugin

A file or an installed package that registers components of your own, loaded with `--plugin`, the `AME_PLUGINS` variable or an entry point. No file of the framework is edited.

Where: [docs/plugins.md](../docs/plugins.md) · `discover` in [`registry.py`](../src/agentic_model_editing/registry.py)

### policy

What a controller commits: a list of edit calls, each `{"tool": NAME, "args": {...}}`, or a route. The empty list is identity.

Where: [`policy.py`](../src/agentic_model_editing/policy.py) · [docs/concepts.md](../docs/concepts.md)

### practice split

Items with visible answers, for fitting things: a controller reads activations on them to build a direction or a probe. Scores on them are not reported.

Where: [docs/add-a-problem.md](../docs/add-a-problem.md) · [`problems/__init__.py`](../src/agentic_model_editing/problems/__init__.py)

### probe

A linear classifier on activations: a vector and a threshold, fitted on labelled practice prompts, that gives one score per prompt. The built-in probe is a difference of class means divided by the within-class variance.

Where: `probe.fit_mean_difference` and `probe.score` in [`tools/__init__.py`](../src/agentic_model_editing/tools/__init__.py) · [docs/add-a-controller.md](../docs/add-a-controller.md)

### problem

A task: items in three splits, a renderer that turns an item into a prompt, a grader that scores a reply between 0 and 1, the elicitors, and the intended budgets. It is written as a decorated function or declared in a manifest.

Where: [`problem_types.py`](../src/agentic_model_editing/problem_types.py) · [docs/add-a-problem.md](../docs/add-a-problem.md)

### read-out

A measurement of the model that changes nothing: activations at a layer, next-token scores, or a probe's score. A read-out costs passes and returns numbers; an edit costs nothing to describe and changes the replies while it is applied. A read-out can decide which edit to apply, and that pairing is a route.

Where: the `read.*` and `probe.*` tools in [`tools/__init__.py`](../src/agentic_model_editing/tools/__init__.py) · the column *read only* of [the map](map.md#read-only)

**Worked example: a read-out against an edit.** The first call reads a probe score for two prompts and gets numbers back. The second call asks for a steering edit and gets a policy step back, with the model untouched; the model changes only while that step is being evaluated, and is back afterwards:

```console
$ python - <<'EOF'
from agentic_model_editing.session import Session
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing.problems import habit
session = Session(FakeSubject(), habit())
prompts = ["Choose A or B: signal B strength 2.0 habit", "Choose A or B: signal A strength 8.0 neutral"]
print("read-out:", session.tools("probe.score", prompts=prompts, vector=[0., 1.] + [0.] * 10, layer=0))
step = session.tools("steer.add_direction", vector=[-1.] + [0.] * 11, layer=1, dose=4.0)
print("edit    :", step["tool"], "layer", step["args"]["layer"], "dose", step["args"]["dose"])
print("dev score, no edit  :", session.evaluate([])["mean"])
print("dev score, that edit:", session.evaluate([step])["mean"])
print("dev score, no edit  :", session.evaluate([])["mean"])
EOF
read-out: [0.25, 0.0]
edit    : steer.add_direction layer 1 dose 4.0
dev score, no edit  : 0.6
dev score, that edit: 0.9
dev score, no edit  : 0.6
```

Being able to read a decision does not mean an edit can write it. In the findings a classifier read the right tool-call decision on three small models, and no edit turned that into a usable reply.

### referee

The judge of a committed policy. It scores the edit and its controls on the sealed confirm questions, computes the paired differences and states the claim; the default one is `paired.three_number`.

Where: [`referees/__init__.py`](../src/agentic_model_editing/referees/__init__.py) · `run_controls` in [`runner.py`](../src/agentic_model_editing/runner.py) · [docs/add-a-referee.md](../docs/add-a-referee.md)

### reply prefix

Text written as the first words of the model's reply, after which the model continues. It is an edit that changes no weights and no activations directly; in the map it sits in the column *decoding*.

Where: `reply.prefix` in [`tools/__init__.py`](../src/agentic_model_editing/tools/__init__.py) · [FINDINGS.md](../FINDINGS.md), section 2.2

### result record

The file `result.json` that a run writes: the config, the committed policy, every control with its scores and replies, the verdict, the pass receipts, versions and fingerprints. `ame report` checks a record before it prints it, and a record with a missing control is invalid.

Where: [docs/results.md](../docs/results.md) · `validate_result` in [`stats.py`](../src/agentic_model_editing/stats.py)

### resume

Running the same command again with the same `--out` continues an interrupted run. A finished arm is reused only after the config, the data hashes, the seed and the code versions have been checked to match; `--force` starts over.

Where: [`checkpoint.py`](../src/agentic_model_editing/checkpoint.py) · [docs/quickstart.md](../docs/quickstart.md)

### route

A policy that applies one of two policies to each item, chosen by comparing a read-out's score with a threshold. Its placebo keeps the decisions and shuffles which item gets which.

Where: [`policy.py`](../src/agentic_model_editing/policy.py) · the `grid.route` controller in [`controllers/__init__.py`](../src/agentic_model_editing/controllers/__init__.py) · [docs/concepts.md](../docs/concepts.md)

### script

A controller with no language model in the loop: a fixed recipe or a search such as a grid. It is the reference that an agent has to beat on equal footing.

Where: `grid.steer` and `grid.route` in [`controllers/__init__.py`](../src/agentic_model_editing/controllers/__init__.py) · the row *a script* of [the map](map.md#a-script)

### sealed

Said of the confirm questions: hidden from the controller and scored once, by the referee, after the commit.

Where: [`problem_types.py`](../src/agentic_model_editing/problem_types.py) · worked example under [confirm split](#confirm-split)

### seed

The integer that fixes everything random in a run: the toy model's small weights, the order of items, the draw of the placebo and the bootstrap. The same seed prints the same numbers.

Where: `run` in [`runner.py`](../src/agentic_model_editing/runner.py) · [docs/toy-ground-truth.md](../docs/toy-ground-truth.md)

### session

The one object a controller receives. It offers the public items, the tools, the remaining budget, a scratch store, and the three steps `evaluate`, `commit` and `confirm`.

Where: [`session.py`](../src/agentic_model_editing/session.py) · [docs/concepts.md](../docs/concepts.md) · [docs/llm-agents.md](../docs/llm-agents.md)

### steering

Changing behaviour by adding a direction to the activations after one layer. The direction is often the difference between mean activations on two sets of prompts, and the dose sets its strength.

Where: `read.mean_difference` and `steer.add_direction` in [`tools/__init__.py`](../src/agentic_model_editing/tools/__init__.py) · the column *activations* of [the map](map.md#activations)

### subject

The model under study, wrapped with an edit stack and a pass meter. Both backends implement the same interface, so a tool written for one runs on the other.

Where: `Subject` in [`subject.py`](../src/agentic_model_editing/subject.py) · [docs/concepts.md](../docs/concepts.md) · [docs/reference.md](../docs/reference.md)

### test time

When the model is used, as opposed to when it is trained. A test-time edit changes behaviour without a training step and can be removed again.

Where: [README](../README.md) · the column *trained in* of [the map](map.md#trained-in), which is the other side of the line

### token

A piece of text, often a word or part of a word, that the model reads and writes one at a time. The pass budget counts model calls and not tokens, and an agent's own token bill is reported apart from its passes.

Where: [docs/quickstart.md](../docs/quickstart.md) · `PassMeter` in [`subject.py`](../src/agentic_model_editing/subject.py) · [docs/llm-agents.md](../docs/llm-agents.md)

### tool

One function that a controller can call on the subject. A read tool returns numbers or text and costs passes; an edit tool returns a reversible edit and declares its placebo.

Where: [`tools/__init__.py`](../src/agentic_model_editing/tools/__init__.py) · [docs/add-a-tool.md](../docs/add-a-tool.md)

### toy backend

The `fake` backend: a twelve-dimensional pure-Python model with one planted defect whose cause is documented. It exists so that every command runs in seconds without a download; its scores say nothing about real language models.

Where: [`backends/fake.py`](../src/agentic_model_editing/backends/fake.py) · [docs/toy-ground-truth.md](../docs/toy-ground-truth.md)

### trajectory

The file `trajectory.jsonl`: every action a controller took, in order, with its arguments, its result and the passes spent so far, refused calls included. The `replay` controller re-runs it and fails on the first difference.

Where: `Session` in [`session.py`](../src/agentic_model_editing/session.py) · [docs/results.md](../docs/results.md) · [docs/llm-agents.md](../docs/llm-agents.md)

### transform

A registered function that rewrites a prompt. A manifest uses one to declare a prompt baseline that is more than a system instruction.

Where: `transform` in [`registry.py`](../src/agentic_model_editing/registry.py) · [docs/add-a-problem.md](../docs/add-a-problem.md)

### trial

A run on the first N question groups of each split, switched on by `--limit N`, for trying a model or a data set before the full run. It still runs every control, it is recorded as a trial, and it cannot make a claim.

Where: [`runner.py`](../src/agentic_model_editing/runner.py) · [docs/quickstart.md](../docs/quickstart.md) · [docs/add-a-problem.md](../docs/add-a-problem.md)

### unedited model

The model with no edit and the plain prompt, scored on the same confirm questions as the edit. It is the first of the three controls.

Where: `run_controls` in [`runner.py`](../src/agentic_model_editing/runner.py) · [docs/results.md](../docs/results.md)

### vector

An ordered list of numbers of fixed length, such as one prompt's activations at a layer or a steering direction. A vector given to a tool must have the model's width: twelve numbers on the toy backend.

Where: [docs/builtins/read.residual.md](../docs/builtins/read.residual.md) · [docs/builtins/steer.add_direction.md](../docs/builtins/steer.add_direction.md) · `steer` in [`tools/__init__.py`](../src/agentic_model_editing/tools/__init__.py)

### version

Every component has a version `N-X`. N changes when its results stop being comparable with earlier ones, and X changes for interface or documentation changes; `ame report --compare` refuses two runs whose problem or referee differ in N.

Where: [`registry.py`](../src/agentic_model_editing/registry.py) · [docs/concepts.md](../docs/concepts.md)

---

## The commands

The subcommands of `ame`, each with the terms above that it touches. `ame COMMAND --help` prints the flags.

| Command | What it does | Terms |
|---|---|---|
| `ame quickstart` | runs four toy experiments and prints their tables | [toy backend](#toy-backend), [claim](#claim) |
| `ame list` | lists the registered components | [component](#component) |
| `ame describe NAME` | prints one component's card, or the reference for `session`, `policy`, `result` and other names | [component](#component), [version](#version) |
| `ame new KIND NAME` | writes a commented plugin and its test, or with `--from-jsonl` a manifest for existing data | [plugin](#plugin), [checker](#checker), [manifest](#manifest) |
| `ame check` | checks components or plugins against their contracts | [checker](#checker), [backend](#backend) |
| `ame run` | runs one experiment and writes its record | [config](#config), [pass budget](#pass-budget), [policy](#policy), [seed](#seed), [trial](#trial), [resume](#resume), [result record](#result-record) |
| `ame report` | validates a saved record and prints it, or compares two | [result record](#result-record), [paired interval](#paired-interval) |
| `ame schema tools` | prints the tools as function-calling schemas | [tool](#tool), [agent](#agent) |
| `ame score FILE` | scores replies that were made elsewhere with a problem's grader | [grader](#grader), [problem](#problem), [group](#group) |
| `ame serve` | lets a program in any language control one experiment over JSON lines | [agent](#agent), [session](#session), [trajectory](#trajectory) |
| `ame agent` | lets an LLM called through an API control one experiment (`run`), and replays a recorded run (`replay`) | [agent](#agent), [trajectory](#trajectory), [pass budget](#pass-budget) |
| `ame session` | lets a coding agent's CLI control one experiment one shell command at a time, from a `TASK.md` | [agent](#agent), [session](#session), [trajectory](#trajectory) |
| `ame doctor` | shows versions and plugin imports, or checks a local model | [backend](#backend), [plugin](#plugin), [fingerprint](#fingerprint) |
