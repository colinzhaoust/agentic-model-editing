# Read and compare results

```python
# tested
import tempfile
from pathlib import Path
import agentic_model_editing as ame
with tempfile.TemporaryDirectory() as out:
    record = ame.run(problem="toy.clean", controller="null", out=out)
    assert ame.validate_result(record) == []
    assert (Path(out) / "result.json").is_file()
    assert not record["verdict"]["claim"]
```

`ame report RUN_DIR` validates before printing. `ame report RUN_A --compare RUN_B` refuses different problem or referee names or first version parts, data hashes, subject configurations or budgets. It prints paired results; it does not invent a ranking across incomparable experiments. `--json` returns the complete record.

| Field | Contents and purpose |
|---|---|
| `budget`, `config`, `status`, `score` | Budget, supplied settings, explicit completion status and mean rule. |
| `verdict.claim_refused` | Every reason a claim was refused. |
| `schema_version` | Record format, currently 2: each arm stores every distinct policy leaf once, in `leaf_table`, and for every item the position of its leaf, in `leaf_index`. Version 1 (0.7 to 0.8.0) stored the leaf of every item in `leaves`. Read a record with `agentic_model_editing.leaf_store.read_record(RUN_DIR)`, which gives every arm its per-item `leaves` whatever the version; `ame report`, `ame report --json` and the benchmark scripts read it that way. |
| `controls.unedited` | Scores, mean, ids, groups, cases and replies without edits. |
| `controls.placebo` | The matched control scores, or an explicit `reason` for absence. |
| `controls.best_prompt` | Best dev-selected elicitor, its confirm scores and replies. Empty elicitor sets require elicitors_note and refuse a claim. |
| `all_baselines` | Only with `--all-baselines`: every prompt baseline on the sealed split, each with `mean`, `n`, `dev_mean`, `chosen_on_dev`, and `difference` and `interval` of edit minus baseline (the referee's paired bootstrap with the run's seed). Its `note` says it is not part of the claim; the verdict never reads it. |
| `protected` | Optional protected problem's unedited and edited confirm evaluations. |
| `edited` | The committed policy's confirm scores and replies, aligned by item. |
| `verdict.means` | Four arm means; unavailable placebo is null. |
| `verdict.comparisons` | Edit minus each control, with group-paired 95% intervals. |
| `verdict.per_case` | Arm means within each case, when cases exist. |
| `verdict.n_items`, `n_groups` | Number of held-out rows and independent resampling units. |
| `verdict.claim` | True only if all three lower bounds exceed zero and added constraints pass. |
| `policy` | A frozen JSON policy or route; references are resolved at commit. |
| `seed` | Seed for toy weights, ordering, placebos and bootstrap draws. |
| `passes` | Controller/referee counts and separate receipts with purpose and batch size. |
| `components` | Problem, referee, controller and available tool names, versions, arguments and source hashes; `components.problem.protected_cases` when the problem declares any. |
| `subject` | Backend, model name, resolved revision and generation configuration. The toy model's revision is the fixed `v1`. |
| `subject.config` | Beside the backend's settings: `max_new_tokens`, `stop` and `problem_decoding`. Three more keys appear only when they have something to say, so a record of a problem without switches looks as it did before they existed: `problem_chat_template` (the problem's chat-template arguments), `baseline_overrides` (for each prompt baseline that has any, the `decoding` and `chat_template` it changes for its own arm), and, when a Hugging Face model samples, `effective_decoding`: the subject's decoding with the problem's merged over it, including the seed. |
| `data_card` | Where the questions come from: source, licence, revision and counts per split. A manifest's card also has a hash per file; the toy problems record that their data is synthetic. |
| `search_notes` | Notes left by a search, for example candidates skipped because no steering direction could be fitted. |
| `fingerprints` | Model-state digests before and after the experiment. They must agree. |
| `data_sha256` | Hash of split items, ids, groups, data, gold replies and cases. |
| `code_version` | Hash of package Python source paths and contents. |
| `library_versions` | Python, framework and any loaded backend dependency versions. |
| `utc_time` | UTC completion timestamp. |

The unedited arm separates improvement from an already-good model. The placebo tests whether the proposed direction or routing matters. The prompt arm tests whether a cheaper prompt change suffices. A missing placebo is recorded, and prevents a benefit claim; it is never silently replaced with an affirmative control.

`trajectory.jsonl` is append-only, one action per line with validated arguments, result and cumulative search passes. An evaluation in it keeps its leaves as the record's arms do (`leaf_table`, `leaf_index`); `leaf_store.read_events(PATH)` gives them back per item, and `Session.trajectory` returns events in that per-item form. Refused metered calls are recorded too. `replay` compares every returned measurement and the confirmed result. Timestamps and controller identity in the outer result may differ; policy, controls, verdict and receipts must agree.
