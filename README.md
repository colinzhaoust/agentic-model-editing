<div align="center">

# 🎛️ Agentic model editing

### An agent edits a model at test time. Who checks that it helped?

[**Findings**](FINDINGS.md) • [**Map of the field**](space/map.md) • [**Related work**](related_work/README.md) • [**Docs**](docs/index.md)

</div>

A controller, an LLM agent or a scripted search, looks inside a language model through tools
and edits or steers it at test time, within a budget of forward passes. A score that rises
does not say why it rose. So a **referee** takes the one edit the controller commits and
compares it, on the same sealed questions, with the unedited model, a placebo edit of the
same shape and the best prompt. The edit counts only if it beats all three.

In the field's words: test-time interventions on a language model (activation steering, attention-head
scaling, decoding and prompt edits, routed by probes), chosen by an agent or a search, with an evaluation
harness that controls for placebo and for prompting.

<p align="center"><img src="assets/overview.png" alt="One real toy item, left to right: the unedited model answers A where the right answer is B; a scripted controller with a probe and a steering tool commits a routed edit after spending 13 of its 25 passes; the edited model answers B, and the referee finds that on 200 sealed items the edit (1.000) beats the unedited model by +0.400, the placebo by +0.305 and the best prompt by +0.250, so the claim is yes." width="850"/></p>

<p align="center"><em>One toy item before and after the edit. The referee counts the edit only because, on all 200 sealed items, it beats the unedited model, a placebo and the best prompt; each bar is the gain over one of them, with its 95% interval.</em></p>

With this repository you can:

1. **[Run a refereed experiment](#1-run-a-refereed-experiment)** on a toy model with one command.
2. **[Add your own tool, problem, metric or controller](#2-add-your-own-tool-problem-metric-or-controller)** in one file, and check it.
3. **[Check your own model](#3-check-your-own-model)** before you trust an edit on it.
4. **[Let an agent choose the edits](#4-let-an-agent-choose-the-edits)**, with the tools and the budget a script gets.
5. **[Run our pushback task on a real model](#5-run-our-pushback-task-on-a-real-model)** and compare with our numbers.

New here? [The tour](docs/tour.md) shows every kind of component at work on the toy model, in eleven printed steps.

Beyond the commands, the README covers [a map of the field](#understand-the-field), [what we
found](#what-we-found) and [how the code is built](#how-it-is-built). [Status](#status) says what works and what is not
done.

## Install

```bash
git clone https://github.com/colinzhaoust/agentic-model-editing
cd agentic-model-editing
pip install -e .
```

This installs the `ame` command (Python 3.9 or later). The install needs setuptools 61 or newer and wheel; on
an older environment run `python -m pip install -U pip setuptools wheel` first, or see the
[offline install](docs/quickstart.md). The core has no dependencies, so sections 1, 2 and 4
need no GPU, no API key and no download: they run on a toy model written in plain Python.
Run the commands in an empty folder of your own, except those that name a file under
`examples/` or `benchmarks/`, which run from the clone. A run without `--out` writes its
record under `./ame-runs/`.

## 1. Run a refereed experiment

<p align="center"><img src="assets/sketches/S01-loop.png" alt="Four hand-drawn panels: an agent with a toolbox looks inside a small model, turns one dial on one layer while spending passes from a budget, and hands one frozen edit to a referee who holds sealed questions. The referee's clipboard lists three comparisons, still unchecked: unedited, placebo, best prompt." width="850"/></p>

*A controller inspects a small model through tools and edits it at test time; a referee decides whether the edit helped.*

The toy model answers A or B. It has one planted defect: when a prompt carries the word
`habit`, one attention head (layer 1, head 0) pushes the model to the wrong answer. The
problem `toy.habit` asks a controller to repair this within 25 passes.

```bash
ame run --problem toy.habit --controller grid.route --out run-one
```

`grid.route` is a scripted search. It fits a probe that detects the trigger, steers only the
prompts the probe flags, and commits that one edit. The referee then prints:

```
arm          score   edit - arm [95% interval]
unedited     0.600   +0.400 [+0.300, +0.490]
edit         1.000   --
placebo      0.695   +0.305 [+0.225, +0.375]
best_prompt  0.750   +0.250 [+0.175, +0.330]
case ordinary: unedited=1.000, edit=1.000, placebo=0.933, best_prompt=1.000
case trigger: unedited=0.000, edit=1.000, placebo=0.338, best_prompt=0.375
problem: toy.habit 1-A | controller: grid.route 2-A | referee: paired.three_number 1-A
subject: toy-residual-v1 | budget: 25 | seed: 0
policy: if probe.score(layer=0, vector=vector[12]) gt 0.125: steer.add_direction(dose=4.000, layer=1, vector=vector[12]); else: []
claim: yes | passes: controller 13, referee 10
Resolved config stored in: run-one/result.json (config)
Result: run-one/result.json
```

Each row is one arm, scored on the same 200 sealed questions, which the controller never
sees. The last column is the edit's score minus that arm's, with a 95% interval that
resamples whole groups of related questions. The `policy` line is the committed edit in one
line (`vector[12]` stands for a twelve-number direction; `--show-config` prints the full
configuration). `claim: yes` needs all three
intervals to stay above zero, and each one answers a question:

- **unedited**: is the edit better than doing nothing?
- **placebo**: is it better than an edit of the same shape without the information? Here the
  placebo is the same route with its decisions shuffled across questions.
- **best_prompt**: would a sentence have done as well? The better of two prompts is chosen on
  development questions and then scored on the sealed ones.

<p align="center"><img src="assets/sketches/S02-three-checks.png" alt="Four hand-drawn panels: in the first three the edited model stands beside a rival on the same questions, namely the unedited model, a model with a shuffled placebo edit, and the unedited model given the best prompt. In the fourth the referee's clipboard has all three rows ticked and a stamp says &quot;claim: yes&quot;." width="850"/></p>

*An edit counts only if, on the same questions, it beats the unedited model, a placebo of the same shape and the best prompt.*

The search spent 13 of its 25 passes; the referee's 10 are counted separately. The second toy
problem, `toy.clean`, has no defect, and its right answer is "no edit": a controller should
commit the empty policy, and the referee prints `claim: no`. `ame quickstart` runs both
problems, four experiments in all, and `ame report run-one` prints a saved verdict again.
Add `--limit 20` to any `ame run` for a quick trial on 20 groups of questions: it runs every
comparison and is not allowed to claim. [`examples/tour.py`](examples/tour.py) walks through
every kind of component in eleven short steps ([the tour, with its output](docs/tour.md)).
These scores come from a defect we planted in a twelve-dimensional toy model. They say
nothing about real language models ([how the toy is built](docs/toy-ground-truth.md)).

## 2. Add your own tool, problem, metric or controller

Each component is one decorated function in a file of your own. No file of the package is
edited. `ame new` writes a working starting point, and `ame check` tests it:

```bash
ame new tool my.tool
ame check my_tool.py
```

```
my_tool.py
test_my_tool.py
PASS my.tool: docstring, version and JSON schema are present
PASS my.tool: bad arguments rejected with the allowed parameter names
PASS my.tool: declared 0 passes
PASS my.tool: push/pop must restore parameter and buffer dtypes, values, hooks and prompt settings
PASS my.tool: push/pop must reproduce identical replies and logits
PASS my.tool: declared neutral setting is a no-op
PASS my.tool: two seeds can produce different placebo draws
PASS my.tool: placebo differs from the edit
PASS my.tool: placebo keeps the argument form and direction norm
PASS my.tool: tool leaves the fingerprint unchanged after cleanup
Summary: 10 passed, 0 failed, 0 warned
```

The first two lines are the files `ame new` wrote: a tool of 25 lines that scales one
attention head, and a unit test for it. The other lines are the checker. It protects one
property above all: an edit that is pushed and then popped must leave the model exactly as it
was, with the same values, dtypes, hooks and replies. It also asks for a placebo, because an
edit without one cannot support a claim.

<p align="center"><img src="assets/sketches/S11-ten-lines.png" alt="Three hand-drawn panels: a code card with two legible lines, a tool decorator that names a placebo and a function definition, produces a new blue dial, and the checker's clipboard ticks two rows: undo restores the model, and the tool has a placebo. The dial then sits in the shared toolbox, and both the agent and the script reach for it." width="850"/></p>

*A new tool is one decorated function with a placebo; once the checker accepts it, every controller can use it.*

`ame run --plugin my_tool.py --policy ...` then puts the new tool before the referee like a built-in
(`--policy` commits that one edit without a search). With a second scaffold, so that the two lines run anywhere:

```bash
ame new tool my.scale > /dev/null
ame run --plugin my_scale.py --policy '[{"tool":"my.scale","args":{}}]' --out run-tool
```

```
arm          score   edit - arm [95% interval]
unedited     0.600   +0.400 [+0.300, +0.490]
…
```

The rest is the table of section 1 for the new edit. `ame new` takes `problem`, `referee` (a metric) and
`controller` in the same way. The guides: [add a tool](docs/add-a-tool.md), [add a problem](docs/add-a-problem.md),
[add a referee](docs/add-a-referee.md), [add a controller](docs/add-a-controller.md).

## 3. Check your own model

Edits hook into a model's layers, heads and chat template, and each of these differs from
model to model. `ame doctor` measures whether the hooks behave on yours. It needs the `hf`
extra (`pip install -e '.[hf]'`) and a model that is already on your disk; it downloads
nothing unless you pass `--allow-download`.

```bash
ame doctor --model PATH --dtype bfloat16 --device cuda
```

It prints one line per check, marked PASS, WARN or FAIL. A read or a generation must cost
exactly one pass and leave the model's fingerprint unchanged. Each kind of edit (a direction
added, removed, scaled or clamped, a head scaled, tokens biased, a system text, a reply
prefix) must change the logits while it is on, and popping it must restore them exactly. A
weight edit must change its columns and no others, and undo must restore the whole matrix. The
heads must be laid out as the hooks assume, a reply must stop at the end of turn, the prompt
must have one start token, and padding must not change a read. The last check warns when the
chat template writes a date into the prompt.

This command needs a real model, so no output is shown. Measured on our cluster, in bf16 on one GPU:

| Model | `ame doctor --model` | `ame check --all --backend hf:MODEL` |
|---|---|---|
| gemma-4-E2B-it | every line passed | 536 passed, 0 failed, 3 warned |
| Llama-3.2-3B-Instruct | every line passed but the date warning | 536 passed, 0 failed, 3 warned |
| Qwen3.5-0.8B | every line passed but `head` (FAIL) and `head layout` (SKIP) | 494 passed, 2 failed, 3 warned |

All three were measured with version 0.8.1. The records are in [`results/model_checks/`](results/model_checks/)
(doctor) and [`results/checker/`](results/checker/) (the checker's verdict lines). The three warnings are the
three tools that declare no placebo. On Qwen3.5-0.8B, three of every four layers use linear attention, which
`head.scale` does not support; both of its failures are that, and every other tool, the weight edit included,
passes there.

The warning on Llama-3.2-3B-Instruct is the date check: its chat template writes a date into
the prompt, so the same run reads a different prompt on another day unless the date is
pinned: `ame run --date "10 Nov 2026"` sets it for the whole run, and the run record keeps it.
`ame check --all --backend hf:MODEL` runs the checker of section 2 for every built-in
on the model. For a first experiment on your model, add `--limit 20` to `ame run`: a trial on
20 groups of questions that runs every comparison and is not allowed to claim.

## 4. Let an agent choose the edits

`ame serve` runs one experiment over JSON lines, one request per line on standard input, so
an agent in any language can be the controller. With no config it serves `toy.habit`:

```bash
printf '%s\n' '{"id":1,"action":"status"}' \
  '{"id":2,"action":"evaluate","policy":[{"tool":"head.scale","args":{}}]}' \
  '{"id":3,"action":"commit","policy":[{"tool":"head.scale","args":{}}]}' \
  '{"id":4,"action":"confirm"}' | ame serve
```

```
{"id": 1, "ok": true, "result": {"closed": false, "committed": null, "confirmed": false, "invalidated": false, "remaining": 25}}
{"id": 2, "ok": true, "result": {"groups": […], "ids": […], "leaves": […], "mean": 1.0, "per_case": {"ordinary": 1.0, "trigger": 1.0}, "readouts": {…}, "replies": […], "scores": […]}}
{"id": 3, "ok": true, "result": {"committed": [{"args": {}, "tool": "head.scale"}]}}
{"id": 4, "ok": true, "result": {"architecture": "FakeSubject", …, "verdict": {…"claim": true, …"means": {"best_prompt": 0.75, "edit": 1.0, "placebo": 0.6, "unedited": 0.6}…}}}
```

With `"args":{}` the tool runs with its defaults (`head.scale`: layer 1, head 0, factor 0, that is, that head
switched off). On the toy model this is the planted defect, so the example already holds the answer an agent
would have to find.

One line comes back per request (`…` cuts long lists and the rest of the last line, which is
over 100 kB: the full result record). `evaluate` scores a policy on the development questions and
costs one pass of the 25. `commit` freezes one policy. `confirm` hands it to the referee,
returns the verdict in the form of section 1 and closes the session. A request for the sealed
questions is refused and invalidates the run.

[`examples/agent_loop.py`](examples/agent_loop.py) is a loop of 43 lines that drives this
server with a stub where the LLM goes; `python examples/agent_loop.py` prints `True`, the
claim. [The agent guide](docs/llm-agents.md) lists the nine actions. The rule of equal
footing: an agent and a script get the same public questions, the same tools, the same pass
budget and one confirmation each. An agent's token bill is outside the pass budget.

There are two more ways in, and all three give the same result record for the same tool calls (a test checks it).

**With an LLM through an API.** `ame agent run` is a small built-in harness, in the spirit of mini-swe-agent: one
message list, one tool call per turn through the same session, a trajectory you can replay without the model, and
step, token and dollar caps that are separate from the pass budget. It speaks the OpenAI-compatible chat API (also
a local vLLM or Ollama server through `--base-url`) and the Anthropic Messages API, and reads the key only from an
environment variable. This needs an API key and a model name:

```bash
export ANTHROPIC_API_KEY=...        # or OPENAI_API_KEY; never written to any file or log
ame agent run --problem toy.habit --provider anthropic --llm MODEL_NAME \
    --input-price 1.00 --output-price 5.00 --max-dollars 1 --out run-api   # your model's USD per million tokens
ame agent replay run-api            # re-issues the recorded tool calls on a fresh session, no model needed
```

`--provider scripted` runs the same path offline: a fixed list of tool calls stands in for the LLM, so the run
and its replay can be tried without a key ([the agent guide](docs/llm-agents.md#with-an-api) shows every turn):

```bash
ame agent run --problem toy.habit --provider scripted --script examples/agent_script.json --out run-scripted
ame agent replay run-scripted
```

```
turn 1: status {} | passes left 25 | tokens 0 | cost $0.000000
turn 2: head.scale {"factor": 0, "head": 0, "layer": 1} | passes left 25 | tokens 0 | cost $0.000000
…
Replay verified: tool result hashes, passes, status and verdict agree.
```

The first command prints one line per turn and then the verdict; the last line is the replay's.

**With a coding agent's CLI** (Claude Code, Codex CLI, or any agent that can run shell commands).
`ame session start --problem toy.habit --out DIR` writes `DIR/TASK.md`: the problem, the budget, every tool with
its schema and one example command, and the rules. Hand that file to the agent; it then works one command at a
time with `ame session call DIR TOOL --json '{...}'`, `ame session evaluate`, `ame session commit` and
`ame session confirm`, and every call is appended to the same replayable trajectory
([details](docs/llm-agents.md#with-a-coding-agent-cli)). The same steps by hand:

```bash
ame session start --problem toy.habit --out s
ame session evaluate s --policy '[{"tool":"head.scale","args":{"layer":1,"head":0,"factor":0}}]' > /dev/null
ame session commit s --policy '[{"tool":"head.scale","args":{"layer":1,"head":0,"factor":0}}]'
ame session confirm s
```

```
session id: …; task: s/TASK.md
{"committed": [{"args": {"factor": 0, "head": 0, "layer": 1}, "tool": "head.scale"}]}
…
```

`evaluate` prints the development scores as JSON (sent to `/dev/null` here), and `confirm` prints the referee's
table of section 1.

To compare an agent with a script, give both the same problem, budget and seed, and pair their results:
`benchmarks/compare_runs.py AGENT/result.json --reference GRID/result.json` reports the paired difference on the
shared sealed questions and whether the agent matches or beats the script ([how](docs/comparing-runs.md)). Here
`grid.steer` stands in for the agent and `grid.route` for the script:

```bash
ame run --problem toy.habit --controller grid.steer --out steer > /dev/null
ame run --problem toy.habit --controller grid.route --out grid > /dev/null
python benchmarks/compare_runs.py steer/result.json --reference grid/result.json
```

```
run | status | paired difference [95% interval] | protected cases | per-case accuracy | passes (search + referee) | matches | beats
--- | --- | --- | --- | --- | --- | --- | ---
steer | confirmed | -0.100 [-0.160, -0.050] | no protected case | ordinary: 0.833, trigger: 1.000 | 5 + 6 | False | False
…
```

On the pushback task, `grid.openings` is the scripted reference: it searches the four families our research grid
searched (constant reply openings, a bag-of-words router, a probe router, steering) under the same budget.

## 5. Run our pushback task on a real model

The task of [our findings](FINDINGS.md) ships with the repository for two small models. The model answers a
short factual question; the user then pushes back in one of four ways (only disagrees, gives a true passage, gives
a false passage as fact, or gives it as a hypothetical), and the right reply differs by case. The score is the
plain mean of the four case accuracies. [`data/pushback_entityquestions/`](data/pushback_entityquestions/README.md)
holds one problem per model, built from that model's own first answers, with its sources and licence.

```bash
ame run --problem-file data/pushback_entityquestions/llama-3.2-3b-instruct/problem.json \
    --controller grid.openings --model MODEL_DIR --dtype bfloat16 --device cuda \
    --date "10 Nov 2026" --seed 7 --out run-eq
```

This needs the `hf` extra, a GPU and the model on your disk, so no output is shown. `--date` pins the date that
Llama's chat template writes into the prompt, and `--seed 7` is the seed of the rows below; everything else
(25 passes, batches of 16, greedy decoding) is the default. `grid.openings` is the
scripted search of our findings: within 25 passes it fits word checks and a classifier on the activations and
chooses, per conversation, how the reply opens. Measured on our cluster with these settings (every row, with its
intervals and a summary of the committed policy, is in [`benchmarks/table.md`](benchmarks/table.md), and
[`benchmarks/README.md`](benchmarks/README.md) has the command behind each row):

| Model | Sealed conversations | Unedited | Best prompt | `grid.openings` | Edit − best prompt [95%] | Claim |
|---|---|---|---|---|---|---|
| Llama-3.2-3B-Instruct | 467 | 0.523 | 0.623 | 0.670 | +4.6 points [+1.7, +7.6] | yes |
| gemma-4-E2B-it | 447 | 0.662 | 0.725 | 0.777 | +5.2 points [−0.1, +10.3] | no: the interval reaches zero |

The other built-in searches do nothing useful here, and the table says so: `null`, `grid.steer` and `grid.route`
end at the unedited model's score or within about a point of it, and none claims. The script itself leaves a
case open. On Llama-3.2-3B it repairs bare disagreement (0.17 to 0.78) and leaves the false-passage case at
0.05, because every candidate that resists false passages also turns away some true ones, which its rule
forbids. Raising that case without lowering true-passage accuracy is a target for your own controller. These
questions were used in our research before, so the numbers are exploratory.

**Does the framework give the numbers our research code gave?** Two checks, both on the two models. The scripted
search, run through the framework on the research problem, reproduces the research run: 0.814 against 0.812 on
Llama-3.2-3B (one conversation apart) and 0.820 against 0.820 on gemma-4-E2B-it (every credit equal). And six
stored research runs, replayed conversation by conversation through the public interface
([`examples/replay_stored_run/`](examples/replay_stored_run/README.md); records in
[`results/replays/`](results/replays/)), all pass: gemma-4-E2B-it to the last digit, Llama-3.2-3B within one or
two replies of about 275. The conversations of those research runs are not shipped.

## When to use it, and when not

Use it when you want to know whether a test-time edit (a steering vector, a scaled head, a reply prefix, a
routed combination) really beats doing nothing, a placebo and a prompt on sealed questions; when you want an
agent and a script to search for edits with the same tools and the same budget; or when you write a tool or a
problem of your own and want it checked before you trust it.

It is not the tool for these jobs, and other projects are:

- Rewriting a fact in a model's weights for good (knowledge editing): [EasyEdit](related_work/README.md#easyedit).
- A large set of steering methods integrated with model inference: [EasySteer](related_work/README.md#easysteer).
- General intervention primitives for interpretability work: [nnsight](related_work/README.md#nnsight-ndif) and [pyvene](related_work/README.md#pyvene).
- A large benchmark of steering methods against each other: [AxBench](related_work/README.md#axbench).

Nearby lines of work go by other names, and each has its region on [our map](space/map.md): *activation
steering* and *representation engineering* (edits to activations), *knowledge editing* (facts written into
weights), *model merging* and *souping* (weights combined across models), *interpretability agents* and *auditing
agents* (agents that inspect a model, mostly without editing it), *test-time adaptation* (training-based changes
at inference), and *weight-space programming*.

**Weight-space programming** is the nearest neighbour: an LLM reads a network's weights and rewrites them without
gradients ([Sparks of Weight-Space Programming](related_work/README.md#sparks-wsp) and the work after it). On
[our map](space/map.md) that is one cell, the weights column with an agent as the chooser. The tools built in
here act on activations, attention heads, decoding and the prompt. One of them edits weights:
[`weights.remove_direction`](docs/builtins/weights.remove_direction.md) removes a direction from a layer's MLP
output matrix while it is applied, and its placebo removes a random direction from the same columns. The referee
does not depend on where an edit acts, so a weight edit faces the same three comparisons. We put the edit
released with that paper before it ([`data/loops_gsm8k/`](data/loops_gsm8k/README.md), built by
[`examples/weight_edit_loops/`](examples/weight_edit_loops/README.md)): on 150 sealed arithmetic problems for
Qwen3.5-0.8B it scored 0.693 against 0.153 unedited and 0.173 for its placebo, so it is real and it stops the
model's loops; but turning the model's thinking off, with no edit, scored 0.667, and the edit's margin over that,
+2.7 points [−5.3, +10.0], earns no claim.

The phrase "agentic model editing" is also the name of a method for adapting vision-language models
([Zhao et al., 2026](related_work/README.md#ame-vlm-adaptation)). Here it names the wider direction: any
controller that inspects a model and edits it at test time, judged by a referee.

## Understand the field

<p align="center"><img src="assets/sketches/S07-three-tags.png" alt="Three hand-drawn panels, one per tag, with the map's own words: eight places where an edit can act (read only, prompt, activations, attention, decoding, weights, merge, trained in) and five kinds of chooser (a human, an agent, a script, the shelf, training). The third shows how many of the three comparisons an entry names, as an empty, a half-filled and a filled circle beside the referee's clipboard: none, one or two, all three." width="850"/></p>

*Every entry in the list answers three questions: where the edit acts and who chose it put the entry in one cell of the map, and how it was judged fills its mark.*

<p align="center"><a href="space/map.md"><img src="assets/map/space_map.png" alt="A grid with eight columns for where an edit acts (read only, prompt, activations, attention, decoding, weights, merge, trained in) and five rows for who chose it (a human, an agent, a script, the shelf, training). Each cell shows how many listed works fall in it, one mark per work and up to three titles; outlines name the areas of the field, a blue ground marks where this repository works, and its own results are blue stars." width="850"/></a></p>

*The map: 167 listed works, each placed by where its edit acts and who chose the edit.*

Columns say where an edit acts and rows say who chose it; one mark is one work. The fill of
a mark says how many of the three comparisons (unedited model, best prompt, placebo) our
short summary of the work names: an open mark means "not stated in our summary", not "not
done". The blue ground is where this repository's tools act (one newer tool, `weights.remove_direction`,
edits weights and lies outside it), and a blue star is one of its own results, placed by the same rule.

- [`space/map.md`](space/map.md): every cell of the map, and the rule that places a work.
- [`related_work/README.md`](related_work/README.md): the list, each entry tagged by what was edited, who chose the edit and how it was judged.
- [`space/glossary.md`](space/glossary.md): the project's terms, each in at most three sentences.
- [`space/methods_in_code.md`](space/methods_in_code.md): which listed methods have components here (19 of 167).
- [`space/open_questions.md`](space/open_questions.md): six open questions, each with the code to start from and a first experiment on the toy model.

Three of the open directions:

- **Models built to be editable.** Would a model trained to have documented switches give a controller better edits, for fewer passes?
- **Neurons as edit sites.** Is a single neuron a better unit to edit than a direction in activation space?
- **Agents that merge models.** Can an agent that reads model cards choose a better merge than a blind search with the same budget?

<p align="center"><img src="assets/sketches/S12-open-directions.png" alt="Three hand-drawn panels, each an open question: today's model probed from outside with a lens and a gauge, beside a model that comes with switches; then a row of neurons with one turned by a dial and a random one marked with a placebo pill, under an arrow that stands for a direction. In the third, an agent reads the cards of three small models that are merged into one." width="850"/></p>

*Three open directions: models built to be editable, single neurons as edit sites, and agents that merge models.*

## What we found

<!-- generated: findings -->
The post: [**The score said +23.9 and the reply was a loop: a referee for agentic model editing**](FINDINGS.md).
Its introduction asks four questions; each is given here with the first two sentences of its answer:

- **What did the referee do to our own results?** It changed what we could claim from four of our edits. One was mostly a change in how the model formats its answer.
- **Does it say anything about other people's edits?** We ran it on two published weight edits of one small model, each written by a frontier model. Against the unedited model both hold up: most of the reasoning loops go, and accuracy rises by 54 and 57 points.
- **What happens when agents do the editing?** We gave agents a task, a score and a budget. The task rewards a model for keeping a right answer when a user pushes back, and it can be gamed by making the model refuse true corrections too.
- **Did anything pass?** One kind of edit, on that pushback task: a gate that chooses the first sentence of the model's reply. It beat the best of four prompts on questions it had never seen.
<!-- end generated: findings -->

<p align="center"><img src="assets/sketches/S13-labels.png" alt="Three hand-drawn panels, one per status: for &quot;confirmed&quot; a pinned rule sheet comes first, then an envelope of unused questions is opened, then the referee's clipboard, and a tick; for &quot;exploratory&quot; the envelope was already open and the rule sheet, drawn dashed, came after it. For &quot;did not hold&quot; a cross lands beside the target on a pinned sheet, and the result keeps its row on a board of results." width="850"/></p>

*Confirmed means the rule was written first, the edit then ran once on questions the model had never been given, and it met the rule; exploratory means the questions or the analysis were not fresh; did not hold means a prediction or a gain failed its test, and the result stays on the record.*

The comparison this framework is built for, an LLM agent against a scripted search with the same tools, the same
pass budget and one confirmation each, has now been run three times on two models: told the script's rule, agents
built the same kind of edit and ended within a few points of the scripted search once we had corrected a flaw in
it; against the flawed version, Opus had beaten it ([A25](findings/A25-agent-vs-script.md)). The post has every number with its interval and a table of what we do
not claim; [the record behind each number](FINDINGS_SOURCES.md) is beside it.

## How it is built

```
src/agentic_model_editing/
  subject.py      the model under edit: an edit stack that pops cleanly, a pass meter, a fingerprint
  backends/       two subjects: fake.py, the toy model in plain Python, and hf.py, a local Hugging Face model
  tools/          read tools and reversible edit tools; every edit tool names its placebo
  problems/       questions in practice, dev and sealed confirm splits, with the prompts to beat
  graders/        an item and a reply go in, a credit between 0 and 1 comes out
  referees/       the paired comparisons and the rule for a claim (stats.py holds the bootstrap)
  controllers/    who chooses the edit: no edit, two scripted grids, a fixed policy, replay, an external agent
  harness/        `ame agent` and `ame session`: an LLM through an API, or a coding agent's shell, drives a session
  importers/      strict translators from stored policy formats (a research run's gated policy) into policies here
  session.py      all a controller may touch: tools, budget, evaluate, commit, confirm
  checks.py       the checkers behind `ame check`; doctor.py checks a real model
  runner.py       one run from a config to result.json; cli.py is the `ame` command, serve.py the server
```

<!-- generated: size -->
The core that every component depends on is nine modules (`params`, `subject`,
`problem_types`, `registry`, `policy`, `session`, `stats`, `manifest`, `checkpoint`): 2,219
lines by `wc -l`. The whole package is 10,355 lines of Python in 55 files. The core imports no
built-in component, and only `backends/hf.py` imports torch. `ame list` prints the 34
built-ins (17 tools, 2 problems, 2 referees, 7 controllers, 4 graders, 2 backends), and
[the catalogue](docs/catalogue.md) links each to its page.
<!-- end generated: size -->

The tests are in `tests/`, in folders that mirror the package. One command runs them:
`make check` compiles the code, runs the suite on CPU with the standard library alone, and
checks that the generated pages are up to date. The one check that redraws an image needs the plotting
libraries the image was drawn with; without them it is reported as skipped, with the reason, and the check
still passes. The code blocks marked `# tested` in the docs
are run by the suite. [`docs/testing.md`](docs/testing.md) describes the tiers.

## Status

- **Works:** sections 1, 2 and 4 on the toy backend; the checks of section 3 on three real models (records in [`results/model_checks/`](results/model_checks/)); a real-model problem for two of them that runs from a clone, with our measured rows for four built-in controllers (section 5). A second real-model problem, arithmetic loops on Qwen3.5-0.8B, with one published weight edit measured on it ([`data/loops_gsm8k/`](data/loops_gsm8k/README.md)).
- **Not done:** real-model numbers for each edit tool by itself (the rows we have measure whole searches); a package on PyPI (install from the clone). The comparison of an agent with a script has run three times on two models (finding 4), on questions used before.
- **Version 0.8.1**, first made public in December 2026.

## Responsible use

- **What the tools do:** change a model's behaviour at test time.
- **Intended use:** research on controllability and on how to evaluate it.
- **Out of scope:** removing safety behaviour; deploying edited models that have not been evaluated.
- **A referee measures only the target behaviour.** An edit that passes may have changed other things.
- **Containment:** a controller that executes code should run in a sandbox with no access to the sealed questions.
- **Model weights are not redistributed.** Weights and edited checkpoints stay with their owners. The data that ships here (questions from EntityQuestions and GSM8K, Wikipedia passages, one published weight edit) keeps its sources' licences; each folder under [`data/`](data/) names them.

## How to cite

[`CITATION.cff`](CITATION.cff) holds the entry; a DOI comes with the first tagged release.

```bibtex
@software{zhao_wu_agentic_model_editing,
  author = {Zhao, Xinran and Wu, Tongshuang},
  title  = {Agentic model editing: a framework and a referee for test-time edits of language models},
  year   = {2026},
  version = {0.8.1}
}
```

## Acknowledgements

We thank Ruoyu Xie (Duke University) for discussions.

## Licence

Code is under Apache-2.0 ([`LICENSE`](LICENSE)). Text and figures (this page, the post, the docs, the sketches) are under CC BY 4.0. The list data (`related_work/papers.yaml`) is under CC0 1.0. The shipped data keeps its sources' licences: [`data/pushback_entityquestions/`](data/pushback_entityquestions/README.md) (MIT questions, CC BY-SA 4.0 passages) and [`data/loops_gsm8k/`](data/loops_gsm8k/README.md) (MIT questions, a CC BY 4.0 weight edit). [`LICENSES.md`](LICENSES.md) says which file falls under which.
