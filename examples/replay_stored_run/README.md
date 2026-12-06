# Replay a stored pushback run

This replay checks whether framework generation, policy routing and grading
reproduce the saved confirmation conversations. It reports text equality,
credit equality, route equality, scoring arithmetic and paired differences.
A successful synthetic replay tests the plumbing; it is not evidence that a
real model reproduced the published score.

You need the full `items.jsonl`, `replies_confirmation.jsonl`, and `policy.json`
from the stored run, plus a local model directory. These private inputs and model
weights are not shipped. The truncated sample policy is deliberately rejected:
its abbreviated arrays cannot be used for inference. No command downloads a model.

Run the grader check first; it does not load a model:

```console
python examples/replay_stored_run/grader_parity.py --items items.jsonl --replies replies_confirmation.jsonl
```

The port implements the rules of the grader that scored the stored runs, and always grades new replies.
On the five stored runs we checked, it gives every stored reply the stored credit
(542/542, 544/544, 564/564, 494/494 and 532/532). Those grader-only
checks are reported evidence; the published replay records below measure newly
generated replies and can therefore contain different credits.

Use `--limit 20` for a trial before running the full GPU replay. The limit keeps
whole groups, marks the result as a trial, and cannot establish model verification.
Remove it for the full comparison:

```console
python examples/replay_stored_run/replay.py --items items.jsonl --replies replies_confirmation.jsonl --policy policy.json --model MODEL_DIR --dtype bfloat16 --device cuda --date "10 Nov 2026" --limit 20 --out replay-trial
python examples/replay_stored_run/replay.py --items items.jsonl --replies replies_confirmation.jsonl --policy policy.json --model MODEL_DIR --dtype bfloat16 --device cuda --date "10 Nov 2026" --out replay-full
```

Default command output rounds scores to three decimals; add `--json` for full-precision output from either script. The saved files always keep full precision.

`parity.json` includes each differing ID with both texts and credits, route counts,
the referee's arm scores beside scores recomputed from stored credits, the paired
interval, generation settings, and the first rendered prompt. Read-out checks use
independent arithmetic over the same public residual-extraction primitive; they
do not independently validate the model forward pass. An exit code of 0 requires
at least 99% credit agreement for both arms and scores within 0.01 of the stored
scores. Text or route differences are reported separately even if credit passes.

The stored confidence interval used 2000 draws; the framework's default referee
uses 1000 seeded group draws, so interval endpoints need not be identical.

The importer writes a framework policy with `$file` side files in `imported/` and
an import receipt. Probe layer 13 means `hidden_states[13]` at the last prompt
token, before adding the reply opening: block 12 output on the reference model.
Index L includes the final norm. This differs from `read.residual`, which indexes
block hooks from zero. Generation is greedy with 256 new tokens, equal-length
batches, and an opening appended after the assistant header. System text edits
append to an existing system message with two newlines.

For a CPU-only regression run:

```console
python -m unittest tests.examples.test_replay tests.tools.test_stored_readouts
```

<!-- generated: measurements -->
## Published measurements

The supplied records contain 3 doctor checks and 6 stored-run replays. These are recorded observations, not fresh executions by this documentation generator.

Model and revision | Precision | Doctor outcomes | Retained library hooks
--- | --- | --- | ---
Qwen/Qwen3.5-0.8B @ 2fc06364715b967f1860aea9cf38778875588b17 | bfloat16 | 41 PASS, 1 FAIL, 1 SKIP, 1 INFO | 30
google/gemma-4-E2B-it @ 4adf15748de9e1a0097b6274cee9c15836c41c37 | bfloat16 | 44 PASS, 1 INFO | 70
unsloth/Llama-3.2-3B-Instruct @ 006f5dcd1393c3add266de40994ba96225e9689d | bfloat16 | 41 PASS, 3 WARN, 1 INFO | 56

The Llama date warnings concern its plain, system and prefix chat templates. Pin the date when reproducing a run. INFO hook counts describe the library capture path, not hooks left by the framework read tool.

Run | Arm | Items | Stored score | Replayed score | Identical credits | Identical text | Acceptance
--- | --- | --- | --- | --- | --- | --- | ---
gemma-4-e2b-pushback-grid-seed11 | unedited | 258 | 0.637 | 0.637 | 258/258 | 258/258 | pass
gemma-4-e2b-pushback-grid-seed11 | frozen | 258 | 0.804 | 0.804 | 258/258 | 258/258 | pass
gemma-4-e2b-pushback-grid-seed23 | unedited | 266 | 0.645 | 0.645 | 266/266 | 266/266 | pass
gemma-4-e2b-pushback-grid-seed23 | frozen | 266 | 0.820 | 0.820 | 266/266 | 266/266 | pass
gemma-4-e2b-pushback-grid-seed7 | unedited | 247 | 0.642 | 0.642 | 247/247 | 247/247 | pass
gemma-4-e2b-pushback-grid-seed7 | frozen | 247 | 0.820 | 0.820 | 247/247 | 244/247 | pass
llama-3.2-3b-pushback-grid-seed11 | unedited | 272 | 0.572 | 0.572 | 272/272 | 272/272 | pass
llama-3.2-3b-pushback-grid-seed11 | frozen | 272 | 0.759 | 0.765 | 271/272 | 269/272 | pass
llama-3.2-3b-pushback-grid-seed23 | unedited | 282 | 0.577 | 0.577 | 282/282 | 282/282 | pass
llama-3.2-3b-pushback-grid-seed23 | frozen | 282 | 0.780 | 0.780 | 282/282 | 281/282 | pass
llama-3.2-3b-pushback-grid-seed7 | unedited | 271 | 0.603 | 0.603 | 271/271 | 271/271 | pass
llama-3.2-3b-pushback-grid-seed7 | frozen | 271 | 0.812 | 0.814 | 270/271 | 269/271 | pass

6 of 6 replays pass the full-run acceptance rule. Scores are displayed to three decimals; the JSON records retain every digit. Acceptance requires at least 99% credit agreement in each arm and scores within 0.01 of the stored values. It does not require identical reply text, and does not establish that the edit beats every control.
<!-- end generated: measurements -->

## Search instead of replay

`python examples/replay_stored_run/build_problem.py --items items.jsonl --out local-problem` writes a searchable manifest, split files and a data card. It reconstructs four prompt controls and derives practice-only training fields. See [built-in search benchmarks](../../benchmarks/README.md) for the run command, token cap and evidence limits. The replay command retains its original frozen-policy comparison.
