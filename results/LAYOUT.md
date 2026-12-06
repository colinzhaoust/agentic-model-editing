# Published measurements

`model_checks/<model_name>.json` holds doctor measurements. A slash in a hub name
is a directory separator, for example `model_checks/ORG/NAME.json`.
`replays/<name>.json` holds one stored-run comparison. Choose a name that includes
the model, seed and run date when several observations exist.

From the repository root:

```console
python scripts/add_record.py doctor.json
python scripts/add_record.py parity.json --name model-seed7
python scripts/generate_models.py
python scripts/generate_catalogue.py
```

The importer refuses absolute paths anywhere in the input, including hidden
fields and map keys. Use `--model-name ORG/NAME` on `ame run`, `ame doctor` and the
replay script; a hub cache snapshot supplies its public name and revision
implicitly. Re-run an old writer or replace its local model path with a public
identity before importing. Do not guess an unavailable revision: use null.

Replay summaries retain counts, scores, intervals, generation settings, library
versions, the exercised components and differing ids. They discard prompts,
reply text and per-conversation routes. Doctor records retain their check values
(the generated diagnostic prompts are framework text). Unknown extra replay
fields are discarded. An existing different observation is never overwritten.

The six replay records in `replays/` are fresh executions of the framework on a GPU cluster
(three stored grid runs per model, Llama-3.2-3B-Instruct and gemma-4-E2B-it, bf16), each imported with
`scripts/add_record.py`. The two doctor records in `model_checks/` come from the same machine and library
versions. The stored conversations themselves are not shipped.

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
