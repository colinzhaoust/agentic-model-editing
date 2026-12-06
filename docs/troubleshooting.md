# Find the first failing boundary

```console
# tested
ame doctor
ame check --all --backend fake
```

`doctor` without a model shows the framework and Python versions, which of the optional model libraries are installed (it looks them up without importing them), and one PASS or FAIL line per plugin source. `ame doctor --model PATH` says `no such folder: PATH` when nothing is there. `check` prints PASS, FAIL or WARN per expectation; a FAIL line says what is wrong and then what to change. A WARN for an unexercised backend is not a claim that it was tested.

| Message | Fix |
|---|---|
| `unknown component '…'; did you mean …?` | Use `ame list`, or load the plugin defining the name. |
| `unknown keys …; allowed: …` | Correct the config spelling. Configs are JSON. |
| `parameter '…' needs a type annotation` | Annotate every public argument after the context parameters. |
| `resume mismatch: … differs from the run already in this folder; use a new --out or --force` | `ame run` found another run's files in `--out`, made with the setting it names (for example `seed` or `config.controller.name`). Give a new `--out`, or add `--force` to replace the old run. The same settings again reuse the finished result instead. |
| `output already contains a run; choose a fresh directory` | `ame agent run` and `ame session start` never reuse or replace a folder: give a new `--out`. |
| `too few groups: 4 < 30 …` | The confirm split has fewer groups than the referee's floor. Add groups, or try the problem with `--limit N`, a trial that cannot claim. |
| `warning: no steering direction: …` | The practice items lack `contrast_positive` / `contrast_negative`, so a built-in search had nothing to steer along and committed no edit. See [add a problem](add-a-problem.md). |
| `expected JSON or a path to a JSON file` | `--policy` and `--json` take inline JSON or a file; check the quoting or the path. |
| `Hugging Face backend needs the extra` | From a clone of this repository, run `pip install -e '.[hf]'` in the same Python environment. |
| `tokenizer has no chat template` | Supply a template or set `chat=False`. |
| `layer must be in [0, …]` | Set controller layer candidates within the model's layer count. |
| `cannot locate the MLP output matrix of …` | `weights.remove_direction` found no weight of shape `[d_model, m]` in that block; the message lists what it looked for and what it found. The architecture needs an entry in `backends/hf.py` (`find_mlp_output`). |
| `columns must be in [0, …]` | A weight edit names a hidden unit the layer does not have; the message gives the number of columns. Leave `columns` out to edit all of them. |
| `prompt baseline …: unknown keys […]; allowed: system, transform, decoding, chat_template` | A baseline carries a key that is not one of the four; a decoding setting such as `temperature` goes inside `decoding`. |
| `weight edit was not restored exactly; reload the model before another run` | An undo wrote the saved weights back and read other bytes. Do not continue with that model object. |
| `refusing to report invalid result` | Read all listed missing or malformed fields. Rerun the experiment instead of filling in invented controls. |

Exit codes are 0 for success, 1 for a failed check or runtime/config error, and 2 for command-line syntax errors. `ame --debug …` shows a traceback. The JSON-lines server returns structured error objects, continues reading requests, and exits 1 if input ends without a successful confirmation. After confirmation, only `status` remains available for transport bookkeeping.

The fake backend vocabulary is A and B. The real backend requires requested logit strings to encode as one token. The same portable tool functions run on either backend, but model dimensions, token strings and problem graders still need suitable inputs.
