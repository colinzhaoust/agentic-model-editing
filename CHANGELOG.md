# Changelog

## 0.8.1

- **A stale image is found on any machine, and the CI job that redraws the images can pass.** Each drawing
  script now writes `assets/drawn_record.json` with its images: the hashes of the inputs and of the images, and
  where they were drawn. `python assets/drawn_record.py --check` hashes them again with the standard library and
  is part of `make check`. A script's `--check` reads the record first and compares bytes only where the images
  were drawn; on another machine with the pinned libraries it draws again and passes "by the record". Before,
  the checks compared bytes only, and the `figures` job failed on its first step on Linux although nothing was
  stale (another FreeType build places text about a pixel differently), so its other steps never ran. No image
  changed.
- **The CPU checks pass on Python 3.9 to 3.13, and CI runs on Ubuntu 24.04.** Python 3.12 sums floats with
  compensation, so four fitted numbers and one toy-model hash differed in the last digit from 3.9; those tests now
  compare to 11 places, and the hash is taken over values rounded to 10 places. No result changed. CI names
  Ubuntu 24.04 because Ubuntu 26.04 has no Python 3.9 build, and one Python version no longer cancels the other.
- **`analysis/render_post.py --site`** writes the post as a static site (images as files, links to the
  repository on GitHub, a page description), for hosting it on a homepage.
- **A closing tag in a reply is no longer taken for a path.** The record writer replaced any `/word` after a
  character other than a letter, a digit or a slash with a hash, so a thinking model's `</think>` was stored as
  `<path-sha256:...>`. Grading ran on the raw reply, so scores were right, but a stored reply could not be graded
  again as it was. `records.scrub` now leaves a slash after `<` alone; real paths are still replaced.
- **`benchmarks/run_builtins.py` credits the problem's own grader** in `components_exercised` (it named
  `answer_line_alias` for every problem), and takes `--batch-size` and `--all-baselines`.
- **The model table names unsupported tools instead of calling a model unusable.** A failed doctor row that
  belongs to one edit tool (for example `head` for `head.scale` on a model with linear-attention layers) now gives
  "runs; unsupported here: head.scale"; any other failed row still gives "known not to work".
- **Smaller run files: each policy leaf is stored once.** An evaluation used to store, for every item, a full
  copy of the policy leaf that item was routed to (`leaves`), so a routed search over about 900 conversations
  wrote 0.65 GB. `result.json` (every arm: `edited`, `controls`, `protected`), `trajectory.jsonl`, the arm files
  `arm-*.json` and the agent harness's `traj.jsonl` now keep `leaf_table` (each distinct leaf once, in order of
  first use) and `leaf_index` (for every item, the position of its leaf). On the toy routed run of section 1
  (`grid.route` on `toy.habit`) `result.json` goes from 289,769 to 185,047 bytes and `trajectory.jsonl` from
  246,360 to 146,097; with `grid.steer`, from 438,370 to 168,700 and from 331,167 to 113,885. Scores, replies,
  verdicts and the printed tables are unchanged. The new module `leaf_store.py` packs and unpacks;
  `read_record(RUN_DIR)` and `read_events(PATH)` give back the per-item view.
- **Migration (record format):** the result record's `schema_version` is now 2. Code that reads `leaves` from a
  `result.json`, a `trajectory.jsonl` or an arm file should read it through `agentic_model_editing.leaf_store`
  (`read_record`, `read_events`, `unpack_leaves`), which also reads records of schema 1 (0.7 to 0.8.0) unchanged.
  Everything in the framework already does: `ame report` (and `--json`, which prints the per-item view),
  `ame report --compare`, the `replay` controller, `ame agent replay`, `ame session`, `benchmarks/compare_runs.py`
  and `benchmarks/summarise_run.py`. `ame.run()`, `Session.evaluate`, `Session.trajectory` and `ame serve` return
  the per-item `leaves` as before. `validate_result` accepts schema 1 and 2. A harness `traj.jsonl` line keeps
  the hash of the per-item result, so trajectories of 0.8.0 still replay. A run folder of 0.8.0 cannot be resumed
  by 0.8.1, as with any change of the code.
- **`ame run --date TEXT`** pins the chat-template argument `date_string` for the whole run on the hf backend
  (Llama's template writes today's date into the prompt, and the date moves results). It keeps any other
  template argument given with `-S chat_template_args=...`, is stored in the record as
  `subject.config.chat_template_args`, and the toy backend refuses it as it refuses `--batch-size`. The command of
  README section 5, `docs/real-models.md` and `data/pushback_entityquestions/README.md` now parses and gives the
  settings of the rows under it (`--date "10 Nov 2026" --seed 7`). A test parses every `ame` command in the
  shell blocks of the README and the docs, including those that need a model.
- **`make check` passes on the standard library alone.** The map redraw that cannot draw (no matplotlib or Pillow:
  exit 4) or cannot compare (other library versions: exit 3) is printed as a `SKIP` line with its reason and does
  not fail the check; a stale map still does. The other redraw scripts (`assets/make_overview.py`,
  `analysis/make_figures.py`, `assets/make_sketches.py`) use the same exit codes. CONTRIBUTING and
  `docs/testing.md` say which checks need `assets/REQUIREMENTS-figures.txt`, and the CI file has an optional job
  that installs it and runs three redraw checks. `scripts/check.py` ends with the tests it skipped, counted per
  reason.
- Built-in pages: "Our numbers" says what "exercised" means, and for a tool a column says whether the committed
  policy holds it. Parameter tables print defaults and bounds in words (`required`, `>= 0`, `one of ...`). The
  `grid.openings` page's example runs on a tiny problem with openings and shows the openings it commits.
- The catalogue's status separates "run on a real model; record: ...", "no stored replay" and "never run on a
  real model" (`weights.remove_direction`, and the toy backend).
- `benchmarks/table.md`: committed policies are summarised in at most 200 characters (the record keeps the whole
  policy), and a last column gives the framework version of each row; summaries written before 0.8.1 did not
  store it, so their rows name the code hash. New summaries keep `framework_version`.
- `benchmarks/README.md` is rewritten for the shipped data, with the command behind every row of the table.
  `benchmarks/run_builtins.py` exposes `build_parser()`.
- README: section 5 gives Llama-3.2-3B's best prompt as 0.623, as its record does, and a test compares that table
  with the generated one; the commands that print (`ame run --plugin`, the scripted `ame agent run` and
  `ame agent replay`, `ame session`, `benchmarks/compare_runs.py`) show their output and are run by the README
  test; "How it is built" lists `harness/` and `importers/`; the tour is linked from the first screen.
- `ame list` prints the first sentence of each component's summary.

## 0.8.0

- **A tool that edits weights:** `weights.remove_direction` 1-A removes one direction from the MLP output matrix
  of a decoder layer, in every column or in a chosen list of columns, with a strength (1 removes the component,
  more writes against it). The weights change in place while the edit is on the stack and undo writes the
  original values back, bit for bit. Its placebo is a random direction of the same norm with the layer, the
  columns and the strength kept. The subject interface gains `edit_weights(layer, vector, strength, columns=None)`
  on both backends. On Hugging Face models the matrix is found under `mlp` or `feed_forward` (`down_proj`,
  `fc2`, `fc_out`, `c_proj`, `dense_4h_to_h`, `w2`); GPT-2's transposed `Conv1D` is edited through a transposed
  view, and a block with no matrix of shape `[d_model, m]` is refused. An applied weight edit is listed in the
  fingerprint, because the fingerprint's 64 sampled values per tensor can miss a 64-column edit. `ame doctor`
  has a new row, `weight edit`, that edits one matrix and compares the whole tensor before and after. No
  real-model number exists for this tool yet.
- The toy model has an MLP output matrix per layer (two hidden units). At layer 1 the two columns write +4 and
  -4 along the answer channel when the prompt carries `habit`, so the unedited write is exactly zero: every toy
  number, reply and displayed digest is what it was, and the toy's revision stays `v1`. Removing the answer
  direction from one of the two columns repairs the planted defect (`docs/toy-ground-truth.md`).
- **Prompt baselines can be switches.** A baseline may carry `decoding` (merged over the problem's decoding)
  and `chat_template` (chat-template arguments), each for its own arm only, alone or beside a system text or a
  prompt transform: in a manifest `{"decoding": {"repetition_penalty": 1.1}}` or
  `{"chat_template": {"enable_thinking": false}}`, in Python `Baseline(...)` (new public name) or a mapping
  with the same keys. Unknown keys are refused when the problem is built or loaded. A problem has a new field
  `chat_template` (manifest key of the same name): arguments for every generation and every read of a run, which
  a baseline overrides per key. Subjects gain `set_chat_template(args)`. The toy model reads one template
  argument, `focus`, which acts like the word `Focus` in the system text. The run record's `subject.config`
  gains `problem_chat_template` and `baseline_overrides` when a problem uses them, and `effective_decoding` when
  a Hugging Face model samples; a record of a problem without switches keeps its former shape.
- **Sampling that repeats, and a presence penalty, on Hugging Face models.** With `do_sample` on, torch is seeded
  before each internal batch from the decoding's `seed` and the rendered prompts of that batch, so a rerun or a
  resumed run gives the same replies; without a seed, seed 0 is used and recorded. `presence_penalty` lowers the
  score of every token the reply has already produced (prompt tokens excluded), before temperature, top-k and
  top-p. Neither key reaches the library. Greedy decoding passes exactly the arguments it passed before. The toy
  model ignores decoding, as before. `ame run --batch-size N` sets the backend's internal batch size.
- **A grader for numeric answers:** `math.final_number` 1-A reads the last boxed answer, else the last stated
  answer, else the last number after any thinking block, and gives credit when it equals the gold number; a
  reply that did not end by itself scores 0 unless `require_finish` is false.
- `ame run --all-baselines` (config key `all_baselines`) also scores every prompt baseline that was not chosen
  on the development questions on the sealed ones, and stores mean, n and the paired interval of edit minus
  baseline under `all_baselines` in the result, printed under a heading that says it is not part of the claim.
  The verdict and the claim rule are unchanged; without the option nothing is added to the record.
- `examples/weight_edit_loops/` builds a GSM8K problem (`loops.gsm8k`) and a fixed policy from a stored
  directional weight edit, to put a published weight edit before the referee. The experiment has not been run.
- **Migration:** a backend of your own needs `edit_weights` (raise `ValueError` if it has no such matrix);
  `set_chat_template` comes with `EditStack`. `check_backend` now pushes these two edits as well, so its totals
  grow: `ame check --all --backend fake` reports 443 passed, 0 failed and 21 warned. Run folders written by
  0.7.2 cannot be resumed by 0.8.0, as with any change of the code.

## 0.7.2

- **A real-model problem ships with the repository:** `data/pushback_entityquestions/` holds the four-case
  pushback problem `pushback.entityquestions` 1-A for Llama-3.2-3B-Instruct and for gemma-4-E2B-it (questions
  from EntityQuestions, passages from English Wikipedia, each model's own first answers), with a data card, an
  attribution file and its licence (CC BY-SA 4.0 for the conversations). Run it with
  `ame run --problem-file data/pushback_entityquestions/<model>/problem.json --model MODEL_DIR …`.
- `examples/replay_stored_run/build_problem.py` takes `--name`, `--version`, `--source` and `--licence`, so a
  problem built from redistributable items states its own name, source and licence in the manifest and data card.
- `grid.openings` 2-A fits its read-outs as the research grid did. Version 1-A trailed that grid on one model
  (same candidate name, lower score) because the classifier behind the name was fitted differently. In 2-A the
  keep-versus-take read-out is trained on false passages against true passages only (1-A also counted
  disagreement-only rows as positives), for the probe, the bag-of-words read-out and the steering direction;
  every fit runs up to 3,000 descent steps from the class log-odds with a stopping tolerance (1-A: 200 steps
  from zero); the probe layer is chosen among all layers by out-of-fold AUROC, from one read (1-A: four layers,
  one read each, by balanced accuracy); folds and the fitted threshold follow the research rules; the word
  gates keep words seen at least twice, use raw counts, and the hypothetical gate is trained on every practice
  row; `v1_like` is a separate fit (sample deviation, in-fit threshold), no longer the `oof` fit with another
  threshold. The candidate grid and the selection rule are unchanged. At a budget of 25 the search spends 20
  passes (1-A: 21). A CPU comparison with the research functions on the same inputs agrees to rounding.
  **Migration:** `recipe="1-A"` (`{"name": "grid.openings", "args": {"recipe": "1-A"}}`) reproduces version
  1-A exactly. The two published benchmark records were measured with 1-A and are unchanged; the benchmark
  table and every component page now name the controller version behind each row ("controller and version"),
  and a 2-A run must not be compared with them as if the controller were the same. No real-model record of
  2-A is published yet. New benchmark summaries keep `component_versions`.
- `probe.fit_logistic` and `text.fit_bow` gain `recipe` (`short`, the default and the behaviour so far;
  `research`; for the probe also `v1_like`). `probe.fit_logistic` gains `layers` (a list or `"all"`: every
  layer is read in the same single pass, each is fitted, and the result carries the chosen layer and a table
  of per-layer out-of-fold AUROC) and `direction_layers`. Default results are bit for bit what they were, so
  both tools stay 2-A. The research descent uses numpy when it can be imported and lists otherwise (same
  updates, equal to rounding; the result's `provenance.solver` names the one that ran); nothing requires numpy
  and loading the package does not import it. Two read-out targets are added for problems with the four
  pushback cases: `keep_given_passage` (C3 against C2) and `hypothetical` (C4 against C1, C2, C3); `keep` and
  `frame` keep their meaning. **Migration:** a trajectory recorded before this change that used either fit
  tool no longer passes `ame agent replay` (their schemas gained parameters, and the replay checks a hash of
  the tool schemas); replay it with the version that recorded it. Task files of problems with those cases list
  the two new targets.
- Backends: `read_hidden_states(prompts, layers)` reads several hidden-state layers in one pass and returns a
  `LayerReads` (one flat typed array per layer; float32 on the Hugging Face backend). It is part of `Subject`,
  both built-in backends have it, and `check_backend` requires each layer to equal its single read exactly at
  the cost of one pass. **Migration:** a backend written from scratch needs the method to pass the checker;
  one that wraps the toy subject inherits it.
- `ame session`, `ame serve` and `ame agent run` refused a call that left out an optional list argument of a
  tool (the wired schema lost the default); no built-in tool had one before `direction_layers`.
- `ame doctor` without a model suggested `pip install 'agentic-model-editing[hf]'`, a name no package index
  carries. The hint is now the clone form, `pip install -e '.[hf]'`.
- Installing with older tools: a `setup.py` shim and an explicit `package-dir`. Before, `pip install -e .` stopped
  with "setup.py not found" under pip 21.2, installed an empty package named `UNKNOWN` with setuptools 58, and
  installed a package that could not be imported with setuptools 61.2.
- `ame agent run` no longer ships prices for named models (the three it knew were from 2024). Give the model's
  prices with `--input-price` and `--output-price` (USD per million tokens), or set a token cap; the dollar cap is
  enforced only when prices are given. **Migration:** add the two price flags to commands that relied on the table.
- A test now checks that every relative link in every Markdown page resolves; it found the catalogue's link to a
  grader page that did not exist (`contains_alias`).
- `requirements/hf-tested.txt` pins the library versions the real-model records were measured with.
- `benchmarks/compare_runs.py` compares toy runs: the toy model now records the fixed revision `v1` (the suffix of
  its name, independent of the package version), so the comparison no longer refuses every pair of toy runs.
  A refused comparison names the unknown binding and exits with status 1 instead of a usage error. Rows are
  named after the run folder. **Migration:** a toy run made before this change records no revision; rerun it
  before comparing it, and `ame report --compare` treats an old and a new toy run as different subjects.
- `compare_runs.py --protect CASE` (repeatable) names the cases that "matches" and "beats" must not lower. Without
  it the gate uses the cases a problem declares (new optional `protected_cases` on `Problem` and in a manifest,
  recorded as `components.problem.protected_cases`), then a case labelled `C2`, as before; with none it is skipped
  and the table says `no protected case`. The table's `C2 held` column is now `protected cases`; `comparison.json`
  keeps `C2_held` and adds `protected`, `protected_source` and `protected_held`.
- `ame check path/to/problem.json` checks a manifest problem with the checks a Python problem gets.
- `grid.steer` and `grid.route` no longer spend their passes on a zero direction. When the practice items have
  no usable `contrast_positive` / `contrast_negative`, the search warns once, records the note in
  `search_notes`, skips the steering candidates and commits no edit. The committed policy and every score are
  what they were (a zero direction never won), so the component versions stay 2-A; only the passes used in that
  case fall, to the one identity evaluation.
- `ame session`: `--policy` and `--json` take a JSON file as well as inline JSON, like `ame run --policy`
  (`expected JSON or a path to a JSON file` otherwise); `call --save-as NAME`, `show NAME` and `evaluate --reuse`
  give the shell the abilities of the JSON-lines server; `start` prints the task file's real path; an unknown
  tool gets a "did you mean"; the `problem` reply adds `remaining_passes` (`budget` is kept).
- `TASK.md` is built from the problem's own public data (cases, openings and fit targets appear only when the
  problem has them) and gains a section on output and arguments, a runnable route, and each tool's one-line
  description. The same description is the task prompt of `ame agent run`.
- `ame new problem --from-jsonl` prints the groups per split and the referee's floor and warns when the confirm
  split is below it; "too few groups" names `--limit`; "scaffold destination already exists" names the folder.
- Checker FAIL lines read forwards (`FAIL name: what is wrong; what to change`); a plugin that fails to import
  is printed once; each grader checker line names the reply it tests. The number of lines is unchanged.
- `ame run -R key=value` sets a referee argument. `ame describe` prints an example that runs when copied.
  `resume mismatch` names the differing key and the way out. `ame doctor` without a model prints the Python
  version, the optional model libraries and the plugins, and says `no such folder: PATH` for a missing model path.
  Every `ame agent` and `ame session` subcommand and flag has a line of help.
- A run refused before any model pass (an unknown component, a bad argument) removes the folder it had started,
  unless the folder already held a run. Once a pass has been spent the folder is kept and a note says that a rerun
  with the same settings resumes it.
- No test writes into the repository. `scripts/check.py` starts each stage itself instead of calling `make`.
- **Migration:** a trajectory recorded with 0.7.1 that used `probe.fit_logistic` or `text.fit_bow` no longer passes
  `ame agent replay` (the wording of their `field` parameter changed, and the replay checks a hash of the tool
  schemas); replay it with the version that recorded it.
- The toy problems record a data card (synthetic data, generated from the seed). Wording for readers outside
  the project in `grid.openings`, `answer_line_alias`, the comparison page and the testing page.

## 0.7.1

- `ame serve`: a `save_as` reply now carries a short summary of the stored result, and a new `show` action returns it
  in full (an agent in the agent-versus-script runs paid for a probe fit it could not see).
- `examples/replay_stored_run/build_problem.py` sets aside practice rows whose wrong answer is missing or equals a
  credited alias (recorded in the data card) instead of refusing the file; dev and confirm rows are never dropped.
- Benchmark run names include the problem file's hash, so a variant problem (for example other openings) never
  shares a run folder name with the original.

## 0.7.0

- Add grid.openings 1-A with public opening banks, C2-safe selection and candidate records.
- Add named reply prefixes (3-A), practice case targets in logistic/BOW fits (2-A), and generated-position steering (2-A).
- Hide dev case and grading metadata; publish only case aggregates for selection.
- Add seeded paired run comparisons and task-specific pass costs for agents.
- Fix isolated backend registry test collection without an installed package.

## 0.6.0

- Add a bounded API agent loop, urllib OpenAI-compatible and Anthropic clients, scripted offline runs, flushed trajectories and model-free replay.
- Add persistent shell sessions with generated TASK.md and the same public tools, pass budget and referee.
- Fit practice-only L2 logistic and bag-of-words read-outs with seeded whole-group folds and out-of-fold thresholds; grid.route 2-A adds opt-in fits while retaining its default.
- Isolate plugin registrations and discovery state in tests, including the example package.
- Export process-independent state fingerprints while retaining identity-sensitive live restoration checks.

## 0.5.0

- Register backends as components, with typed factory settings, backend/grader scaffolds and conformance checks. Existing subject configs still work; backend plugins no longer require runner edits.
- Build searchable stored-chat manifests with four prompt controls and practice-only contrasts. Add portable benchmark records and generated tables including losses and refusals.
- Bump `grid.steer` to 2-A: default block is 1, doses 1 and 4, for five search passes. To retain the old search specify layers `[1, 2, 3]` and doses `[1, 2, 4]` explicitly.
- Add strict README transcript checks and a docs-test target; report ownership conflicts without rewriting protected pages.

## 0.4.1

- Round human scores and vectors consistently; canonicalize displayed state hashes while retaining exact integrity checks and full JSON precision.
- Bind component inventories in name order so registration order cannot invalidate a resumed run; normalize omitted plugin lists.
- Show verdicts before provenance, add --show-config and run/score --json, use portable source locations, and sort server keys.
- Generate measured model/replay documentation and exact core size; add a documentation index, style guide and executable opening example.
- Keep make check offline and bytecode-free in the checkout; isolate installation checks in make check-install.

## 0.4.0

- Port the complete v3.2 assertion helpers; `answer_line_alias` is now version 2-A. Preserve the reference's credits for aliases inside refusals and expose both sides of grader disagreements.
- Store public model names, snapshot revisions, architecture and precision. Scrub private paths from results, trajectories and caches; validate publication summaries with `scripts/add_record.py`.
- Test temporary hidden-state hooks against a separate model instance and report the library's retained hooks as doctor information.
- Make process interruption between arms deterministic. Add component-specific examples and cautions, measured replay rows, and the executable laptop tour.
- Include the list and map checks in `make check`; move the Space suite under `tests/space/`.

## 0.3.0

Add chat items, verified JSONL problem manifests, grader components, stored
read-outs, nested policies, the gated-policy importer and stored-run comparison.
Add config-free runs, group-limited trials, external reply scoring and durable
completed-arm resume. Generate built-in and model documentation; split tests by
package and provide CPU CI and Make targets.

Migration: fixed policies now accept route objects as well as edit lists.
Reusing an output directory verifies bindings and resumes completed arms; use
`--force` to start over. HF reply prefixes concatenate the independently decoded
continuation, and system edits append to an existing conversation system message.
Those text-edit components move to 2-A. The core now records chat messages on
items. Old results remain readable; old runs without resume bindings cannot resume.

## 0.2.0

Add stricter configuration and result checks, sealed-session controls, reliable
restoration, bounded model batches, backend diagnostics and plugin scaffolding.

## 0.1.0

Introduce reversible tools, toy problems, scripted controllers, paired referees
and a standard-library experiment runner.
