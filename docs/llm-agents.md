# Let an agent control the experiment

Use the API harness, a coding agent with a shell, or JSON lines. All three use the public session tools, the same controller pass budget, one confirmation, and the same referee. Model tokens and API dollars are separate from model passes.

## With an API

Run the whole path offline first. The scripted provider proposes a fixed head edit; it is a transport demonstration, not evidence that an LLM discovered the edit. From the checkout after installation:

```sh
ame agent run --problem toy.habit --provider scripted --script examples/agent_script.json --out runs/scripted
ame agent replay runs/scripted
ame agent replay runs/scripted --fake-model
```

The command prints one line per turn and the verdict below. `result.json` contains the full record. `traj.jsonl` is appended and flushed after each event; replay verifies tool-result hashes, pass counts and the verdict. Fake-model replay sends the recorded replies through the loop itself. Use a fresh output directory for each new API run.

<!-- scripted-output -->

```text
turn 1: status {} | passes left 25 | tokens 0 | cost $0.000000
turn 2: head.scale {"factor": 0, "head": 0, "layer": 1} | passes left 25 | tokens 0 | cost $0.000000
turn 3: evaluate {"policy": [{"args": {"factor": 0, "head": 0, "layer": 1}, "tool": "head.scale"}]} | passes left 24 | tokens 0 | cost $0.000000
turn 4: commit {"policy": [{"args": {"factor": 0, "head": 0, "layer": 1}, "tool": "head.scale"}]} | passes left 24 | tokens 0 | cost $0.000000
turn 5: confirm {} | passes left 24 | tokens 0 | cost $0.000000
arm          score   edit - arm [95% interval]
unedited     0.600   +0.400 [+0.300, +0.490]
edit         1.000   --
placebo      0.600   +0.400 [+0.300, +0.490]
best_prompt  0.750   +0.250 [+0.175, +0.330]
case ordinary: unedited=1.000, edit=1.000, placebo=1.000, best_prompt=1.000
case trigger: unedited=0.000, edit=1.000, placebo=0.000, best_prompt=0.375
problem: toy.habit 1-A | controller: external 1-A | referee: paired.three_number 1-A
subject: toy-residual-v1 | budget: 25 | seed: 0
policy: head.scale(factor=0, head=0, layer=1)
claim: yes | passes: controller 1, referee 6
```

For an OpenAI-compatible service, set `OPENAI_API_KEY` in your environment, then run:

```sh
ame agent run --problem toy.habit --provider openai --llm MODEL_NAME --input-price 1.00 --output-price 5.00 --max-steps 30 --max-dollars 1 --max-tokens 30000 --budget 25 --out runs/openai
```

For Anthropic, set `ANTHROPIC_API_KEY` in your environment:

```sh
ame agent run --problem toy.habit --provider anthropic --llm MODEL_NAME --input-price 1.00 --output-price 5.00 --max-steps 30 --max-dollars 1 --max-tokens 30000 --budget 25 --out runs/anthropic
```

`MODEL_NAME` is a model your endpoint serves, and the two prices are that model's, in USD per million input and output tokens, from the provider's price page (the numbers above are stand-ins). No prices are built in, because they change; without them the dollar cap cannot be enforced, so the run then needs a token cap and records its cost as unknown. A local OpenAI-compatible server needs no key if it accepts unauthenticated requests:

```sh
ame agent run --problem toy.habit --provider openai --llm local-model --base-url http://localhost:8000/v1 --max-tokens 30000 --out runs/local
```

Use `--api-key-env VARIABLE` to read another environment variable. There is no key argument and no saved credential. The trajectory records only the endpoint host. `--input-price` and `--output-price` override USD per million tokens. Unknown prices require a token cap; their cost is recorded as unknown. Prices are estimates, not billing statements. The optional `litellm` provider is loaded only when requested and installed.

Caps cover turns, elapsed seconds, input/output/total tokens, dollars and consecutive malformed calls. They are checked before every request; a response can exceed the remaining cumulative token or dollar allowance. Output is bounded per request. Errors return to the model as tool results. Only one tool executes per turn; extra calls get errors. A reply without a tool call ends the conversation. A cap leaves `status: not_confirmed` by default. `--confirm-on-cap` explicitly replaces any candidate with `[]` and confirms the unedited model.

## With a coding-agent CLI

Create the session and hand its generated task file to Claude Code, Codex CLI, or any agent with a shell:

```sh
ame session start --problem toy.habit --budget 25 --seed 0 --out runs/shell
claude "Read runs/shell/TASK.md and complete that experiment using its ame session commands."
# Or:
codex "Read runs/shell/TASK.md and complete that experiment using its ame session commands."
```

The one-line prompt is: “Read DIR/TASK.md and complete that experiment using its ame session commands.” The task file is built from the problem's own public data: its cases, openings and fit targets, the pass budget and costs, the rules, how the commands print and take arguments, one runnable route, and every tool with its one-line description, schema and an example command. `ame session start` prints the file's path. CLI token spending belongs to the coding agent and is not measured by the session.

A complete manual sequence, one command per process:

```sh
ame session start --problem toy.habit --budget 25 --seed 0 --out runs/manual
ame session status runs/manual
ame session items runs/manual --split dev
ame session call runs/manual head.scale --json '{"layer":1,"head":0,"factor":0}'
ame session evaluate runs/manual --policy '[{"tool":"head.scale","args":{"layer":1,"head":0,"factor":0}}]'
ame session commit runs/manual --policy '[{"tool":"head.scale","args":{"layer":1,"head":0,"factor":0}}]'
ame session confirm runs/manual
```

Every command prints one JSON value on stdout, and `confirm` prints the verdict table. `--json` (tool arguments) and `--policy` take inline JSON or the path of a JSON file, as `ame run --policy` does. Three more abilities match the JSON-lines server below:

```sh
ame session call runs/manual read.mean_difference --json args.json --save-as direction   # replies {"$ref": "direction", "summary": ...}
ame session show runs/manual direction                                                   # the stored result in full
ame session evaluate runs/manual --policy route.json --reuse                             # keep generated replies for later routes
```

A stored name can stand in for any list or object argument, for example `"vector": {"$ref": "direction"}` inside a policy. A mistyped tool name gets a suggestion (`unknown tool 'head.scal'; did you mean head.scale, …?`), and the `problem` reply gives the passes left as `remaining_passes` (`budget` holds the same number, for older clients).

Each command rebuilds the session from its checked journal before applying one new action. It charges the same logical passes as an uninterrupted session, although reconstructing earlier reads takes compute again. Keep the problem data and local model available at their original paths. Commands lock the directory; after a process crash, remove `.session-lock` only once that process has stopped. The journal and task file are portable JSON/text, not a sandbox against an agent that ignores instructions. Use public commands for experiment data; never inspect the sealed split.

## Over JSON lines

```sh
printf '%s\n' '{"action":"commit","policy":[]}' '{"action":"confirm"}' | ame serve --out runs/server
```


```python
# tested
from agentic_model_editing.session import Session
from agentic_model_editing.backends.fake import FakeSubject
from agentic_model_editing.problems import habit
session = Session(FakeSubject(), habit())
schemas = session.tool_schemas()
assert all(set(schema) == {"name", "description", "input_schema"} for schema in schemas)
session.commit([])
session.confirm()
```

A Python controller receives this Session. An agent in another language can use `ame serve config.json`. Send one JSON object per stdin line. Each stdout line is one response with the same optional `id`, `ok`, and either `result` or `error: {type, message}`. No banners or progress messages appear on stdout.

| Action | Request fields | Result |
|---|---|---|
| `problem` | none | Public split sizes, cases, elicitor names, openings, fit targets, budgets, the passes that remain (`remaining_passes`), score and pass definition. |
| `items` | `split` | Public item id, group, rendered prompt and declared public fields; confirm refused. |
| `list_tools` | none | Function-calling schemas. |
| `call` | `name`, `args`, optional `save_as` | Measurement or unapplied edit descriptor; with `save_as`, `{"$ref":"name","summary":…}`, where the summary keeps scalars and gives long lists by length. |
| `show` | `name` | The full result stored under `name` by an earlier `save_as`. |
| `evaluate` | `policy`, optional `split` | Per-item scores, replies and mean on dev or practice. |
| `commit` | `policy` | Frozen policy with resolved scratch references. |
| `confirm` | none | Complete result record; also writes result.json. |
| `status` | none | Remaining budget, committed policy, confirmed, closed and invalidated flags. |

Here are the requests for a minimal complete session:

```json
{"id":1,"action":"status"}
{"id":2,"action":"commit","policy":[]}
{"id":3,"action":"confirm"}
```

The [complete request/response transcript](../examples/serve_transcript.jsonl) contains every response, including the full confirmation record. It is generated from a real server process. Both the server and the saved transcript sort JSON keys. The protocol retains full floating-point precision. Bad requests return an error object; they do not terminate the transport. A sealed-split access invalidates the experiment. Ending stdin before confirmation records status not_confirmed, scores identity, and exits 1. A successful confirmation closes experimental operations; status remains available.

The 43-line [reference loop](../examples/agent_loop.py) sends requests, reads schemas and drives a deterministic stub model. Its stub proposes a fixed head edit so the example needs no SDK, credentials or network. For a real API client use `ame agent run` above; choose policies from dev measurements and handle refused budget requests. Run it after installation:

```console
# tested
python -c "from examples.agent_loop import main; main()"
```

Equal footing means the same public practice/dev items and fields, tools, budget, and one explicit commit and confirmation. An agent's token bill is outside the model-pass budget; report it separately when comparing costs. The server meters reads and evaluations exactly as the Python interface does.

To audit an experiment, use controller `{"name":"replay","args":{"path":"original/trajectory.jsonl"}}` with the original problem, backend, seed, budget, referee and plugin versions. Replay re-executes successful and refused calls and checks their outputs. It fails on the first mismatch. Keep the original trajectory immutable. This is reproducibility checking, not isolation against hostile Python code.

`serve` accepts `--plugin`, `--out`, `--seed`, `--budget` and `--force`, like `run`.
