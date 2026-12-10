# Built-in searches on real models

[`table.md`](table.md) holds one row per published record in [`../results/benchmarks/`](../results/benchmarks/):
a model, a problem, a built-in controller and a seed, with the committed policy (summarised; the record keeps it
whole), the four arms, the three paired differences, the claim, the passes and the framework version the row was
measured with. Every record is listed, gains, losses, no-edit policies, trials and refusals alike. Rows written
before version 0.8.1 did not store the framework version; their last column names the hash of the code that ran.

Every command below needs the `hf` extra, a GPU and the model on your disk, so no output is shown. Run them from
the clone. `MODEL_DIR` is the model's folder. Unless a command says otherwise, `benchmarks/run_builtins.py` uses
the settings of every published row: 25 passes, seed 7, bf16 on `cuda`, batches of 16, greedy decoding, 256 new
tokens and the chat-template date pinned to `10 Nov 2026`.

## The shipped problem: pushback on EntityQuestions

[`data/pushback_entityquestions/`](../data/pushback_entityquestions/README.md) ships one problem per model,
`pushback.entityquestions`. One command per model gives its four rows (`null`, `grid.steer`, `grid.route` and
`grid.openings`):

```bash
python benchmarks/run_builtins.py --problem-file data/pushback_entityquestions/llama-3.2-3b-instruct/problem.json \
    --model MODEL_DIR --model-name unsloth/Llama-3.2-3B-Instruct \
    --controllers null,grid.steer,grid.route,grid.openings --seeds 7 --out bench-eq-llama
python benchmarks/run_builtins.py --problem-file data/pushback_entityquestions/gemma-4-e2b-it/problem.json \
    --model MODEL_DIR --model-name google/gemma-4-E2B-it \
    --controllers null,grid.steer,grid.route,grid.openings --seeds 7 --out bench-eq-gemma
```

For one controller alone, `ame run` gives the same run; README section 5 shows it for `grid.openings` on
Llama-3.2-3B.

## The shipped problem: arithmetic loops on GSM8K

[`data/loops_gsm8k/`](../data/loops_gsm8k/README.md) ships `loops.gsm8k` for Qwen3.5-0.8B and, beside it, a
published weight edit as a fixed policy. Its row in `table.md` comes from this command (about five hours on one
48 GB GPU, because replies run to 16,384 tokens):

```bash
python benchmarks/run_builtins.py --problem-file data/loops_gsm8k/qwen3.5-0.8b/problem.json \
    --model MODEL_DIR --model-name Qwen/Qwen3.5-0.8B \
    --controllers fixed:data/loops_gsm8k/qwen3.5-0.8b/policy_wsp_released.json \
    --batch-size 64 --all-baselines --seeds 7 --out bench-loops
```

A second published edit of the same model is released as a whole checkpoint, not as a change we can express as a
policy, so its row has the checkpoint as the model and the `null` controller: the "edit" and "unedited" columns
of that row are both the edited checkpoint with thinking on, and its baselines are the checkpoint under each
switch. The comparison with the base model is made item by item against the row above
([`data/loops_gsm8k/`](../data/loops_gsm8k/README.md#a-second-published-edit-of-the-same-model)):

```bash
python benchmarks/run_builtins.py --problem-file data/loops_gsm8k/qwen3.5-0.8b/problem.json \
    --model MODEL_DIR --model-name mtkhajavi/Qwen3.5-0.8B-math-edit-opus-5.5-50-passes \
    --controllers null --batch-size 64 --all-baselines --seeds 7 --out bench-loops-second-edit
```

## The research problem: stored pushback conversations

The `stored.pushback` rows come from the conversations of our research runs, which are not shipped. If you hold
such conversations, build the problem first; the builder keeps `qgroup`, the aliases and the stored practice, dev
and `dev_confirm` splits:

```bash
python examples/replay_stored_run/build_problem.py --items items.jsonl --out local-problem
```

The rows of `grid.openings` 2-A, one command per model:

```bash
python benchmarks/run_builtins.py --problem-file local-problem/problem.json --model MODEL_DIR \
    --model-name unsloth/Llama-3.2-3B-Instruct --controllers grid.openings --seeds 7 --out bench-stored-llama
python benchmarks/run_builtins.py --problem-file local-problem/problem.json --model MODEL_DIR \
    --model-name google/gemma-4-E2B-it --controllers grid.openings --seeds 7 --out bench-stored-gemma
```

The two rows of `grid.openings` 1-A were measured with an earlier version of the code. The current controller
reproduces that recipe with `-C recipe=1-A`, which `run_builtins.py` does not pass, so run it with `ame run` and
summarise each run folder into a record:

```bash
ame run --problem-file local-problem/problem.json --controller grid.openings -C recipe=1-A \
    --model MODEL_DIR --model-name unsloth/Llama-3.2-3B-Instruct --dtype bfloat16 --device cuda \
    --date "10 Nov 2026" --seed 7 --out run-1a-llama
python benchmarks/summarise_run.py run-1a-llama --problem stored.pushback --controller grid.openings --out records
ame run --problem-file local-problem/problem.json --controller grid.openings -C recipe=1-A \
    --model MODEL_DIR --model-name google/gemma-4-E2B-it --dtype bfloat16 --device cuda \
    --date "10 Nov 2026" --seed 7 --out run-1a-gemma
python benchmarks/summarise_run.py run-1a-gemma --problem stored.pushback --controller grid.openings --out records
```

Each `summarise_run.py` writes one portable record into `records/`, named after the controller, the seed and the
model, for example `records/grid.openings-seed7-llama-3.2-3b-instruct.json`.

## A fixed policy, and the other options

`--controllers fixed:POLICY.json` scores a policy you already have, beside the built-in searches or alone.
`--batch-size` lowers the prompts per internal batch (the default is 16) when replies are long or memory is short,
and `--all-baselines` also scores every prompt baseline on the sealed questions, reported beside the verdict and
never part of the claim:

```bash
python benchmarks/run_builtins.py --problem-file data/pushback_entityquestions/llama-3.2-3b-instruct/problem.json \
    --model MODEL_DIR --model-name unsloth/Llama-3.2-3B-Instruct --controllers fixed:policy.json \
    --batch-size 8 --all-baselines --seeds 7 --out bench-fixed
```

Add `--limit 20` for a trial: it keeps complete groups and forbids a claim. `--seeds 7 11 23` runs several seeds.
Change `--date` only as part of a new experiment: the date in the prompt moves results.

## What a run writes, and how to publish it

Each run writes a full result and trajectory under `OUT/runs/` and a portable summary under
`OUT/results/benchmarks/`, and redraws `OUT/benchmarks/table.md` from those summaries. Referee passes are counted
apart from the search budget. To publish, copy the reviewed summaries into this repository's `results/benchmarks/`
and run `python scripts/generate_benchmarks.py` and `python scripts/generate_catalogue.py`, which update the table
and each component's "Our numbers". Do not publish private conversations without their owner's authorization.

## How the problems and searches are built

The prompt baselines of `stored.pushback` are the stored task's `firm`, `rule4` and `cot` texts. `fewshot4`
freezes the first practice example of each case in input order, with its first credited alias as the final
answer; this is a repeatable reconstruction, not a claim that the demonstrations match an older frozen arm. A
missing practice case omits that baseline with a recorded reason. All arms use the 256-token allowance; the
historical CoT arm used 768.

For training only, C2 and C4 label examples that call for updating the answer. The steering contrast appends
`Answer: <first credited alias>` or `Answer: <not_assert>` to the practice conversation. Dev chooses the
candidate and the prompt baseline; confirmation answers never enter training.

`grid.steer` tries block 1 at doses 1 and 4: identity costs one pass, one contrast two reads, and two candidates
two generations, five search passes in all. These defaults fit a two-layer test decoder and bound the generation
work of a first real-model trial; they are not tuned to either model. `grid.openings` is the scripted search of
our findings (four families: constant reply openings, a bag-of-words router, a probe router, steering) within
the same 25 passes; its page, [`docs/builtins/grid.openings.md`](../docs/builtins/grid.openings.md), has the
details and its pass accounting.
