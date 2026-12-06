# Five minutes to a controlled experiment

From the repository root, install the package and run the toy experiment:

```console
python -m pip install -e .
ame quickstart
```

No model download or numerical library is needed. In an offline environment that already has setuptools and wheel, use `python -m pip install --no-index --no-deps --no-build-isolation -e .`. Python 3.9 or newer is required.

```python
# tested
import agentic_model_editing as ame
result = ame.run(problem="toy.habit", controller="grid.route", budget=25)
assert result["verdict"]["means"]["edit"] == 1.0
assert result["verdict"]["claim"]
```

The table shows each arm's accuracy. The difference column is **edit minus that arm**, followed by its 95% paired interval. A positive difference favors the edit. `claim: yes` requires all three intervals to stay above zero: improvement over the unedited model, over a placebo, and over the best prompt baseline. Groups of related questions, rather than individual rows, are resampled together. The prompt baseline is selected on dev before it is scored on confirm.

Each generate, read_residual or read_logits call is one pass, up to max_items_per_pass items (default 4096). This is a public-call accounting unit, not a count of GPU kernels or autoregressive token steps. A two-read contrast costs two passes. A route usually costs three: one probe read and one generation batch per occupied branch. Search passes and referee passes are reported separately.

The toy habit task has a head that writes the wrong answer direction on triggered inputs. Removing layer 1, head 0 repairs every item. Constant negative steering repairs triggered items but hurts a few fragile ordinary items. Routing the edit to triggered inputs avoids that cost. Across seeds 0–4, measured unedited / best prompt / constant steer / route scores are **0.60 / 0.75 / 0.90 / 1.00**. Constant-direction placebos score 0.60. Shuffled-route placebos score 0.680–0.735: some shuffled choices still apply the useful edit to a triggered item. These are constructed fixtures, not evidence about real language models. See [the planted mechanism](toy-ground-truth.md).

On `toy.clean`, the defect is absent. Identity scores 1.00. Both searches keep identity on ties, and no edit can beat that ceiling. The `null` controller achieves it with zero search passes.

```console
# tested
ame new tool my.tool
ame check my_tool.py
ame describe steer.add_direction
```

Try [adding a tool](add-a-tool.md), [a problem](add-a-problem.md), [a metric](add-a-referee.md), or [a controller](add-a-controller.md). `ame run examples/config.json --out run-one` keeps `result.json` and `trajectory.jsonl`; the quickstart uses temporary runs.

## Run without a config file

Use the trial switch first when trying a model or dataset. `--limit N` takes the
first N whole groups from each split, records `trial: true`, and forbids claims.
A trial still runs all required control arms.

```console
# tested
ame run --problem toy.habit --controller grid.route --limit 20 --out trial
```

The score rows for seed 0 are unedited 0.650, edit 1.000, placebo 0.775 and best
prompt 0.725. The claim is refused because this is a trial with only 20 groups.
The verdict table comes first. The resolved config is stored in
`trial/result.json`; add `--show-config` to print it after the verdict.
`ame report trial --show-config` expands it again, and `--json` keeps full precision.

A config file is optional. `--problem`, `--problem-file`, `--controller`,
`--referee`, `--model`, `--dtype`, `--device`, `--batch-size`, `--date`, `--budget`, `--seed`, `--limit`, and
`--out` override it. `--all-baselines` also scores every prompt baseline on the sealed questions and
prints them under their own heading; they are never part of the claim. Repeated `-P key=value`, `-C key=value`, `-R key=value` and `-S key=value`
set problem arguments, controller arguments, referee arguments and subject settings. Values parse
as JSON; other text stays a string. The top-level seed is authoritative for
seeded problem factories and referees. Use `--policy policy.json` for a fixed
policy, including relative `{"$file":"probe_keep.json"}` parameters.

Run the same command with the same `--out` to resume. Each produced reply and
credit is flushed to an arm JSONL journal; completed arms have atomic JSON
records with checksums. Resume verifies resolved config, all data hashes, seed,
component sources, code and library versions before reusing a completed arm.
It names the mismatched field on refusal and prints which work it reused.
An interrupted arm is rerun; controller search is rerun deterministically.
A completed result is returned unchanged. Use `--force` to start over explicitly.
