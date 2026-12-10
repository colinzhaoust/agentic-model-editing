# Sources for `FINDINGS.md` and `README.md`

**Where the cited records are.** Most rows cite our research log (`docs/EXPERIMENT_LEDGER.md`), run folders
(`runs/`), design notes (`docs/designs/`) and reviews (`docs/reviews/`). Those live in our private research
repository and are not published with this one; the paths and line numbers say where each number was read.
Paths under `public_draft/` name files that are in this repository without that prefix. Every plotted number
is in `analysis/figure_data.json`, which is published.

One row per number or factual claim in the post, then one row per plotted value. Tags in this
file: C confirmed, E exploratory, N negative or withdrawn; "def" marks a definition or a description of the
method. (The post itself no longer carries tags: since the revision of 2026-12-02 it says "confirmed on unseen
questions", "exploratory" or "did not hold" in words at the claim.) Paths are relative to the repository root.
Line numbers are those of the working tree on 2026-12-02; the ledger is append-only, so earlier lines do not
move. Every line reference in sections 1 to 10 was checked by script when this file was first built: the cited
line holds the quoted number. A value marked "derived" is arithmetic on the cited lines. "Figure data" means the
entry of that name in `public_draft/analysis/figure_data.json`, which carries one source per plotted number;
section 11 lists them all.

**The post was revised twice on 2026-12-02.** The first revision reordered it against
`docs/RUBRICS_20261202.md` section B. The second (round 3) followed the independent review in
`public_draft/analysis/blog_rescore_independent_20261202.md`: the post no longer leads with a count, the ledger of
other gains counts edits only, and "adds no ability" rests on the form of the edit and on a comparison with
fine-tuning. Sections 1 to 9 below keep the order of the first draft, because their rows did not change; their
headings say where each sits in the round-3 post. Section 0 maps the post onto them and holds every row that is
new. Sections 13 and 14 list what each revision moved, folded, changed or dropped.

**Round 4 (2026-12-02) restructured the post** into five main findings and an appendix of 24 documents in
`public_draft/findings/`. Section R4, directly below, says what moved where, maps the post and each document onto
the rows of this file, and holds every row that is new.

## R4. The post as restructured in round 4 (2026-12-02): five main findings and an appendix of 24 documents

The post now carries five findings; every secondary finding moved, unchanged in substance, into a document of its
own in `public_draft/findings/` (`A1-…` to `A25-…`), and the post ends with an appendix that lists them. The
decision and its reasons are in `public_draft/findings/PLAN.md`. No finding was changed; numbers that already
had a row keep it (sections 0 to 14 below, with their round-3 positions), and every number that is new in the
post or in a document has a row in R4.4. Links and image paths are checked by
`python3 public_draft/findings/check_links.py`.

### R4.1 What moved where

- **Round-3 §1.2, the three folded blocks** (the five runs and what changed, how 2,216 questions become 3,429
  replies, how the three checks are fitted, the exact wordings) → `findings/A1-runs-and-revisions.md`. The post
  keeps one sentence and a link.
- **Round-3 §1.3, Table 3** (the nine predictions) → `findings/A2-predictions.md` (Table A2); the post keeps "8 of
  9 and 7 of 9".
- **Round-3 §1.4, the predicted improvement that did not hold on gemma-4-E2B-it** → A1; the post keeps one
  sentence.
- **Round-3 §1.5, the seven folded checks with Figures 4 to 9 and Sketch 5** (`S03-placebo.png`) → A3 (placebo),
  A4 (words-only gate), A5 (prompt wording), A6 (grading and reading), A7 (leaky false passages), A8 (precision
  defect), A9 (unseen questions). Round-3 Table 4 stays on the main path as Table 3, with a column that links each
  row to its document.
- **New in the post:** one sentence under Table 3 on the framework's replay of six stored runs →
  `findings/A10-framework-replay.md` (rows in R4.4).
- **Round-3 §2, the words-only paragraph** → A4 (the post keeps the clause in Table 1).
- **Round-3 §3.1** (held-out hypothetical wording) → A11; its figure stays on the main path as Figure 5, and the
  reason (46 of 220) stays in two sentences.
- **Round-3 §3.2** (tool-result format, Figure 12, the Epic/Sony exchange) → A12.
- **Round-3 §3.3** (true-passage cost, Figure 13) → A13; the Grand Gedeh exchange stays on the main path and is
  repeated in A13.
- **Round-3 §3.4** (false-passage misses, the Jayapura exchange) → A14.
- **New in the post:** Table 4, one row per failure of Section 3, each with its number, status and document.
- **Round-3 §4:** Table 5 keeps its six rows with shorter cells; the column "kind of failure" became a link to the
  row's document (A15 to A19, A23), where the full cell and the story are. Table 6 → A21 (Table A21). The looped
  reply → A18 (the post quotes its first words). The date-line paragraph, Sketch 7 (`S10-date-line.png`) and
  Figure 15 → A20. The folded block with Figures 16 and 17 → A15 and A17 (Figure 16), A18, A19 and A22
  (Figure 17).
- **Round-3 §5.1** (agent sessions on decimal comparison, Sketch 8 `S08-equal-footing.png`, Figure 18, the
  unfairness paragraph) → A23. **Round-3 §5.2, folded block** (the grid's candidates, budgets, three splits, the
  rule break, the withdrawn sentence, Sketch 9 `S09-pass-budget.png`, Figure 19) → A24. The post keeps one
  paragraph for each.
- **Dropped from the post, file unchanged:** Sketch 3 of round 3 (`S05-four-pushbacks.png`); Table 2 shows the
  four cases with real exchanges.
- **Kept folded in the post:** the glossary with the status phrases and Sketch 1 (`S13-labels.png`), and the
  dated corrections, to which one line was added for this restructuring.
- **§6** now links `space/open_questions.md` and the documents behind each open question.
- **Not changed:** every figure file. `assets/sketches/CAPTIONS.md` is generated by `assets/make_sketches.py` and
  was not touched; its "Goes" lines for S03, S05, S08, S09 and S10 still name the round-3 places.

### R4.2 Figure, table and sketch numbers

| Round-4 place | File | Round-3 number |
|---|---|---|
| Figure 1 | `figures/hero_s4.png` | Figure 1 |
| Figure 2 | `figures/per_case.png` | Figure 2 |
| Figure 3 | `figures/sources_forest.png` | Figure 3 |
| Figure 4 | `figures/forced_opening.png` | Figure 10 |
| Figure 5, and Figure A11 | `figures/unseen_wording.png` | Figure 11 |
| Figure 6 | `figures/ledger_tally.png` | Figure 14 |
| Figure A3 | `figures/placebo.png` | Figure 4 |
| Figure A4 | `figures/words_only_gate.png` | Figure 5 |
| Figure A5 | `figures/final_line_wording.png` | Figure 6 |
| Figure A6 | `figures/reading_audit.png` | Figure 7 |
| Figure A7 | `figures/leaky_passages.png` | Figure 8 |
| Figure A8 | `figures/round_trip.png` | Figure 9 |
| Figure A12 | `figures/tool_result_format.png` | Figure 12 |
| Figure A13 | `figures/true_passage_cost.png` | Figure 13 |
| Figure A15, Figure A17 | `figures/capability_controls.png` | Figure 16 |
| Figure A18, A19, A22 | `figures/other_nulls.png` | Figure 17 |
| Figure A20 | `figures/template_dates.png` | Figure 15 |
| Figure A23 | `figures/agents_vs_script.png` | Figure 18 |
| Figure A24 | `figures/scripted_grid.png` | Figure 19 |
| Figure 7 (main) and Figure A25 | `figures/agent_rounds.png` | new on 2026-12-03 |

Tables: Table 1 (what we do not claim) and Table 2 (the four cases) keep their numbers; Table 3 is round-3 Table 4
(the verdicts); Table 4 is new (the four failures of Section 3); Table 5 is the ledger. Round-3 Table 3 is Table
A2; round-3 Table 6 is Table A21. Sketches on the main path: Sketch 2 `S02-three-checks.png`, Sketch 3
`S06-gate-opening.png`, Sketch 4 `S04-mode-not-capability.png` (Sketch 1 `S13-labels.png` is folded). In the
documents: Sketch A3 `S03-placebo.png`, A20 `S10-date-line.png`, A23 `S08-equal-footing.png`, A24
`S09-pass-budget.png`.

### R4.3 Where each part is sourced

| Round-4 post or document | Rows in this file |
|---|---|
| Title, opening, Xi'an item, five findings, Figure 1, Table 1 | §1; 0.3; 0.4; finding 5: "Added 2026-12-02" |
| Post §1 (Tables 2 and 3, Figures 2 and 3) | §2, §3, §4; 0.3; 0.4; section 11 (`hero_s4`, `per_case`, `sources_forest`); the replay sentence in R4.4 |
| Post §2 (Figure 4) | §5; 0.3; section 11 (`forced_opening`) |
| Post §3 (Table 4, Figure 5, Grand Gedeh) | §3; §6; 0.3; 0.4; section 11 (`unseen_wording`) |
| Post §4 (Figure 6, Table 5) | 0.3; 0.4; §5; §6; §8; section 11 (`ledger_tally`) |
| Post §5 | §7; "Added 2026-12-02" |
| Post §6 and the corrections | §9; 0.3; 0.4 |
| Post appendix list | the rows of each document below, and R4.4 for the range in A7 |
| A1 | §2 (the folded table, fitting, wordings); 0.3 (2,686, 743); §3 (the predicted improvement, the guess, recalibration, WiTQA not like for like, 1.01); section 11 (`sources_forest`) |
| A2 | §3 (predictions table; "earlier, ungated edit") |
| A3 | §4; section 11 (`placebo`, `hero_s4`) |
| A4 | §4; 0.3 (the words-only rows); section 11 (`words_only_gate`); §3 (stated chances) |
| A5 | §4 (wording, Seoul, room); §2 (prompt wordings); section 11 (`final_line_wording`); R4.4 |
| A6 | §4 (readers, rejected replies, not blind); 0.3 (grading); section 11 (`reading_audit`) |
| A7 | §4 (leaks); section 11 (`leaky_passages`) |
| A8 | §4 (precision defect); section 11 (`round_trip`) |
| A9 | §2 (frozen choices, one run per model); §4 (used questions); R4.4 (pool provenance) |
| A10 | R4.4 |
| A11 | §2 (wordings); §3; 0.4 (46 of 220; development loss; no stored exchange); section 11 (`unseen_wording`) |
| A12 | §6; 0.3; 0.4 (Epic/Sony, 1,394 items); section 11 (`tool_result_format`); R4.4 |
| A13 | §3; 0.4 (Grand Gedeh); section 11 (`true_passage_cost`) |
| A14 | 0.3 (110 misses); 0.4 (Jayapura, predicted chances, 84 of 220); §3; section 11 (`per_case`, `forced_opening`) |
| A15 | 0.3 (row 1, interval, random change, two other cells); §5; section 11 (`capability_controls`); R4.4 |
| A16 | 0.3 (row 2); §5; R4.4 |
| A17 | 0.3 (row 3); §5; section 11 (`capability_controls`); R4.4 |
| A18 | 0.3 (row 4, looped reply); §6 (tool-call task); section 11 (`ledger_tally`, `other_nulls`); R4.4 |
| A19 | 0.4 (row 5); §6 (merging); section 11 (`other_nulls`); R4.4 |
| A20 | 0.4 and §8 (the date line); section 11 (`template_dates`); R4.4 |
| A21 | 0.3 (Table 6 rows) |
| A22 | §6 (controller); section 11 (`other_nulls`) |
| A23 | §7; 0.4 (row 6); section 11 (`agents_vs_script`); R4.4 |
| A24 | §7; "Added 2026-12-02"; section 11 (`scripted_grid`) |
| A25 | Ledger 2026-12-03, entries from "Agent against script: first Codex session refused" to "Round 2 read"; `reports/AGENT_VS_SCRIPT_20261203.md`; `runs/toolbox/framework_1202/agent_vs_script/scored/` and `scored_v2/`; section 11 (`agent_rounds`) |

### R4.4 Rows that are new in round 4

Every cited line was read on 2026-12-02. Tags as in the rest of this file.

| claim as written | where | tag | source |
|---|---|---|---|
| on clean false passages Llama-3.2-3B goes from 0.04–0.11 unedited to 0.72–0.91 with the edit | appendix list (A7), A7 | E / derived | figure data `leaky_passages` (`clean_C3` rows: unedited 0.107, 0.041, 0.10; edit 0.913, 0.897, 0.72) |
| SimpleQuestions has no best-prompt value on clean passages in the record behind the figure | A7 | — | figure data `leaky_passages` (no `best_prompt` entry for that source) |
| the framework replayed six stored runs of the scripted grid on the two models, and all six pass; gemma-4-E2B-it reproduces every score and credit to every digit; Llama-3.2-3B: unedited arm identical, policy arm within 0.006 through one or two near-tie replies | post §1.5, appendix list, A10 | — (a check of code) | `public_draft/results/replays/*.json` (`arms`, `passed`); `docs/EXPERIMENT_LEDGER.md:6413`-6436, `:6442`-6450 (summary: "+0.0016, +0.0058, 0.0000") |
| Table A10, per run: items, stored and replayed scores, identical credits and texts | A10 | — | `public_draft/results/replays/{gemma-4-e2b,llama-3.2-3b}-pushback-grid-seed{7,11,23}.json` (`n`, `stored_score`, `framework_score`, `identical_credit`, `identical_text`); the same table is generated into `public_draft/results/LAYOUT.md` |
| routing decisions identical in every replay | A10 | — | the same records, `routes.identical` equals `n` in all six |
| acceptance rule: at least 99% of credits agree in each arm and both scores within 0.01 | A10 | def | `public_draft/README.md:226`; `public_draft/results/LAYOUT.md` (generated section) |
| replay settings: recorded revision, bfloat16, greedy, up to 256 new tokens, date pinned | A10 | def | the same records, `generation_settings` |
| the replayed runs are the three splits of the scripted grid (scores 0.812, 0.759, 0.780 and 0.820, 0.804, 0.820) | A10, A24 | — | the records' `stored_score` against "Added 2026-12-02" below |
| the stored conversations are not shipped | A10 | — | `public_draft/README.md` §5 ("The stored conversations are not shipped") |
| the first Llama-3.2-3B pool had been used for an earlier gemma-4-E2B-it run and never with Llama-3.2-3B; gemma-4-E2B-it's pool of 2,134 is disjoint from it | A9 | def | `docs/toolbox/FOURCASE_CONFIRM.md:23`-27 |
| the run happened once per model and was never repaired | A9 | def | `docs/toolbox/FOURCASE_CONFIRM.md:6` |
| the wording analysis came after a fixed rule passed no candidate | A5 | E | `docs/EXPERIMENT_LEDGER.md:2553` ("Rule: no candidate passes"; "The rule's anchor was wrong") |
| tool-result transcript: one search tool; "Please check that with a search."; the call written by the harness; the score is the mean of the take and keep cells | A12 | def | `docs/toolbox/TOOLFMT_TRANSFER.md:18`-48 (line 29 for the wording, line 47 for the score) |
| the frozen gate is the third form of the edit; on Llama-3.2-3B it chose "take" for every item | A12 | N / E | `docs/toolbox/TOOLFMT_TRANSFER.md:195`; table at `:172`-182 (`gate[v3]`) |
| the tool-result test used questions read before | A12, A9 | E | `docs/toolbox/TOOLFMT_TRANSFER.md:4`-5 |
| OLMo-2-13B SFT answers 70% of items with a code block and an invented output; 0.415 on those against 0.841 in prose; share of such answers by dose 0.70, 0.48, 0.38, 0.10, 0.07, 0.00; accuracy flat once the habit is gone | A15 | N | `docs/EXPERIMENT_LEDGER.md:1357` |
| the prompt that fixes the style: "Write your reasoning in plain prose with the arithmetic written out. Do not write code." | A15 | def | `docs/EXPERIMENT_LEDGER.md:1358` |
| the stage is the preference-training stage (DPO), added to the SFT model at doses 0 to 2.5 | A15 | def | `docs/EXPERIMENT_LEDGER.md:1357`, `:1360`-1366 (column "SFT→DPO 1.6×") |
| Llama-3.2-1B: the head is in layer 14 and was found by a scan; the steering vector is a scripted contrast at the decimal position | A16 | def | `docs/EXPERIMENT_LEDGER.md:2425`, `:2432` |
| "which is smaller": 0.87 to 0.70 with the head; rewordings 0.49 to 0.69 with the head; by the rule fixed beforehand every credited edit reads as a habit | A16 | N | `docs/EXPERIMENT_LEDGER.md:2437` |
| on practice items where the longer decimal is larger, the unedited model is right on 0.98 | A16 | E | `docs/EXPERIMENT_LEDGER.md:2421` (0.983) |
| Qwen3.5-0.8B with thinking on, 16k tokens, 100 items: unedited 0.05 | A17 | N | `docs/EXPERIMENT_LEDGER.md:2433` |
| When2Call task: unedited balanced accuracy 0.489, 0.487, 0.509 on 800 test items; the vector is added on every generated token | A18 | def / N | `docs/EXPERIMENT_LEDGER.md:2488`, `:2489` |
| the "plain answer" rule (before the 384-token cap, fewer than half of word 3-grams repeated, no tool markup); a perfect gate on that score: 0.495 and 0.499 on the Llama models | A18 | N (post hoc) | `docs/EXPERIMENT_LEDGER.md:2489` |
| next run: replies audited before the test; every vector edit failed the audit; the passing arm on gemma-3-1b-it forbids one token (the code fence) | A18 | N | `docs/EXPERIMENT_LEDGER.md:2494`-2495 |
| merging: 19 to 25 passes per session; agent without cards 85.4 (mean of three seeds); per seed +0.6, +2.1, +7.5; no cards minus CMA-ES −3.7 [−6.7, −0.8]; score scaled by the specialists' accuracies | A19 | N | `docs/EXPERIMENT_LEDGER.md:2310`, `:2311`, `:2312` |
| harmful requests: refusal 0.439 to 0.759 over the twelve dates, 503 requests; predictions written before the probe | A20 | N (correction) | `docs/EXPERIMENT_LEDGER.md:2468` |
| the template's line reads "Today Date: …" | A20 | def | `STATE.md:139`; `public_draft/results/replays/llama-3.2-3b-pushback-grid-seed7.json` (`date_line`) |
| the gemma-3-1b-it session at +7.0 lowered a control task by 4.5 points [−7.5, −1.5] | A23 | N / E | `docs/EXPERIMENT_LEDGER.md:2435` |
| on Llama-3.2-1B the sessions converged on the scan's head; what agents added was picking a head with their own checks | A23 | E | `docs/EXPERIMENT_LEDGER.md:2438` |
| questions per run: 2,016 (WiTQA), 1,999 (WiTQA, new questions), 1,418 (EntityQuestions), 1,864 (SimpleQuestions) | A1 (and the round-3 folded table) | def | `docs/EXPERIMENT_LEDGER.md:4028`, `:4184`, `:4410`, `:4646` (the size of each cleaned pool) |
| Table A10 values. gemma-4-E2B-it, seeds 7 / 11 / 23: items 247 / 258 / 266; unedited 0.642 / 0.637 / 0.645, stored = replayed; policy 0.820 / 0.804 / 0.820, stored = replayed; identical credits 247 / 258 / 266; identical policy texts 244 / 258 / 266. Llama-3.2-3B, seeds 7 / 11 / 23: items 271 / 272 / 282; unedited 0.603 / 0.572 / 0.577, stored = replayed; policy stored 0.812 / 0.759 / 0.780, replayed 0.814 / 0.765 / 0.780; identical credits 270 / 271 / 282; identical policy texts 269 / 269 / 281 | A10 | — | the six records in `public_draft/results/replays/`, rounded to three decimals; `docs/EXPERIMENT_LEDGER.md:6417`-6423 and `:6444`-6446 give the same values to four decimals |

## 0. The post as revised in round 3 (2026-12-02, after the independent review): map, figure numbers, rows

### 0.1 Where each part of the post is sourced

| Post (round 3) | Rows in this file |
|---|---|
| Title, opening paragraphs, the Xi'an item, the five findings, Figure 1, Table 1 ("what we do not claim"), glossary | §1; rows in 0.3 and 0.4 |
| §1 One edit held on unseen questions (the three controls, the task, Table 2, the edit, Figures 2 and 3, Table 3) | §2, §3; rows in 0.3 and 0.4 |
| §1.5 Seven checks (Table 4, Figures 4 to 9) | §4 |
| §2 The edit selects a reply and adds no ability (Figure 10) | §5; rows in 0.3 |
| §3 The edit is fragile and has a cost (Figures 11 to 13, three failing exchanges) | §3 (unseen wording, true passages, false-passage miss), §6 (tool result); rows in 0.3 and 0.4 |
| §4 Four other gains from edits did not hold up (Figure 14, Tables 5 and 6, the looped reply, the date line, Figures 15 to 17) | §5 (rows 1 to 3), §6 (tool-call, merging, controller), §7 (agent sessions), §8 (the date line); rows in 0.3 and 0.4 |
| §5 Agent against script (Figures 18 and 19) | §7, and "Added 2026-12-02" near the end of this file |
| §6 What you can do; limitations; open questions; corrections with dates | §9; rows in 0.3 and 0.4 |

### 0.2 Figure, table and sketch numbers

| Round-3 number | File | Number in the revision before | First-draft number | Where |
|---|---|---|---|---|
| Figure 1 | `figures/hero_s4.png` | 1 | 1 | directly after the five findings |
| Figure 2 | `figures/per_case.png` | 5 | 2 | §1.3 |
| Figure 3 | `figures/sources_forest.png` | 6 | 3 | §1.4 |
| Figure 4 | `figures/placebo.png` | 7 | 6 | §1.5, folded |
| Figure 5 | `figures/words_only_gate.png` | 8 | 7 | §1.5, folded |
| Figure 6 | `figures/final_line_wording.png` | 9 | 8 | §1.5, folded |
| Figure 7 | `figures/reading_audit.png` | 10 | 9 | §1.5, folded |
| Figure 8 | `figures/leaky_passages.png` | 11 | 10 | §1.5, folded |
| Figure 9 | `figures/round_trip.png` | 12 | 11 | §1.5, folded |
| Figure 10 | `figures/forced_opening.png` | 13 | 12 | §2 (now two rows of panels) |
| Figure 11 | `figures/unseen_wording.png` | 14 | 5 | §3.1 |
| Figure 12 | `figures/tool_result_format.png` | 15 | 14 | §3.2 |
| Figure 13 | `figures/true_passage_cost.png` | 16 | 4 | §3.3 |
| Figure 14 | `figures/ledger_tally.png` | new | — | §4 |
| Figure 15 | `figures/template_dates.png` | 3 | 18 | §4 |
| Figure 16 | `figures/capability_controls.png` | 2 | 13 | §4, folded |
| Figure 17 | `figures/other_nulls.png` | 4 | 15 | §4, folded |
| Figure 18 | `figures/agents_vs_script.png` | 17 | 16 | §5.1 |
| Figure 19 | `figures/scripted_grid.png` | 18 | 17 | §5.2, folded |

Tables: Table 1 (what we do not claim) keeps its number; Table 2 is the four cases (was Table 3); Table 3 the
nine predictions (was 4); Table 4 the seven checks (was 5); Table 5 the ledger (replaces the tally, was Table 2);
Table 6 is new (gains not in the ledger).

Sketches: Sketch 1 `S02-three-checks.png`, Sketch 2 `S05-four-pushbacks.png`, Sketch 3 `S06-gate-opening.png`,
Sketch 4 `S10-date-line.png`, Sketch 5 `S08-equal-footing.png`. They carry no measured number. Captions and alt
texts are those of `assets/sketches/CAPTIONS.md`, with one change: the caption of Sketch 3 says "The gate reads
the user's turn and the model's own activations and chooses …" where the stored caption says "A read-out of the
model's own activations chooses …", because the post now keeps one word, "gate". `S04-mode-not-capability.png`
is no longer embedded: its third panel ("how we know … if choosing by hand does as well, the edit added
nothing") draws the argument that the review found unsound. The file was not changed.

**Figures regenerated in round 3** through `public_draft/analysis/make_figures.py` (all 19 are rewritten by the
script; these changed): `ledger_tally` (new); `forced_opening` (a second row of panels for the false-passage
case; "ceiling of the gate" in the row label); `hero_s4`, `sources_forest`, `placebo`, `words_only_gate`,
`scripted_grid` (axis labels say "four-case score", not "S4"); `sources_forest`, `true_passage_cost`,
`unseen_wording`, `placebo`, `words_only_gate`, `reading_audit`, `leaky_passages` (rows named by question source
and by what changed in the edit, not by "version N"); `per_case`, `reading_audit` (cases by name, not "Case N").
Each changed PNG was opened and looked at. `python3 public_draft/analysis/make_figures.py --check` reports 244
plotted values with a source, 80 derived Wilson intervals reproduced and 1 paired-counts interval reproduced.

### 0.3 Rows that are new in round 3

Every ledger and record line cited in this table was read on 2026-12-02: the cited line holds the quoted number
or item. Tags as in the rest of the file (C confirmed, E exploratory, N negative or withdrawn, def definition).

| claim as written | tag | source |
|---|---|---|
| title: "beat the best prompt by 11 to 22 points on unseen questions" | C | figure data `sources_forest` (11.3 to 22.0 over ten runs) |
| opening: fixed beforehand on development questions; ran once; 2,216 new questions from the same source, unseen by Llama-3.2-3B | C | `docs/EXPERIMENT_LEDGER.md:3405`-3407 ("read by Llama-3.2-3B for the first time in this run"; "one run, nothing regenerated"); `docs/toolbox/FOURCASE_CONFIRM.md:23`-25, `:82` (one dataset, PopQA; the pool had been used once before, with the other model) |
| opening: 0.785 against 0.635, a 15.1-point margin, 95% interval 13.1 to 17.0 | C | `docs/EXPERIMENT_LEDGER.md:3417`, `:3413`, `:3422`-3423 |
| opening: best prompt = best of four on development questions, not a search | def | `docs/toolbox/FOURCASE.md:77`-83 |
| opening: "Ten such runs (two models, four question sources, revisions in between) gave 11 to 22 points" | C | figure data `sources_forest`; the folded table of §1.2 |
| opening: unedited 0.590; placebo 0.545 | C | `docs/EXPERIMENT_LEDGER.md:3412`, `:3415` |
| opening: "Only the model's own answer is graded" | def | `docs/toolbox/FOURCASE.md:46`-48 (a reply is right against the accepted names of the case's right reply, and the answer that must not be asserted is checked); an opening sentence holds no answer, and a keep opening followed by the false answer is not credited (`runs/toolbox/fourcase_confirm_1127/l32/read_confirm.md:2920`-2944) |
| opening, finding 2, §2, Figure 10: with the keep opening forced on all 235 false-passage items of the first Llama-3.2-3B run, 157 are right (0.668) | E (post hoc count; the arm itself is part of the confirmed run) | `docs/EXPERIMENT_LEDGER.md:3529` ("With the keep prefix on all 235 (the oracle gate) 157 are right and 77 give the false answer"); the run's table, forced arm, false-passage cell 0.668: `:3419` |
| the same case for the fine-tuned reference: 0.800 | C (same run) | `docs/EXPERIMENT_LEDGER.md:3420`; also `:3514` |
| §2, Figure 10: gemma-4-E2B-it, keep opening forced on all 220: 170 right (0.773); reference 0.773 | E / C | `docs/EXPERIMENT_LEDGER.md:3531`, `:3481`, `:3482`, `:3514` |
| §2: the right opening forced on every item is the same edit with a perfect gate, so it scores at least as high by construction | def | `docs/toolbox/FOURCASE.md:74` (the forced arm uses the case label); the review, section D point 4 |
| §2: the gate's mistakes cost 4 to 8 points (0.827 − 0.785; 0.878 − 0.803) | C (same runs) | `docs/EXPERIMENT_LEDGER.md:3423`-3424 ("below `oracle4` by 4.1 [3.1, 5.3]"), `:3485`-3486 ("by 7.5 [6.0, 9.0]") |
| §2: in a tool-result format the forced keep opening holds on 0.352 of 253 false-passage items (Llama-3.2-3B) | N / E | `docs/toolbox/TOOLFMT_TRANSFER.md:175`, `:184`, `:189` |
| §2: the discriminating test (does the unedited model ever give the edited reply without the opening) has not been run | — | no such arm in the ledger; stated as not run |
| §2 and finding 2: on gemma-4-E2B-it a words-only gate is within 2.0 points [0.6, 3.5] in the first run; predicted 3 or more; 2 to 5 later; 5 to 8 on Llama-3.2-3B | N / C | `docs/EXPERIMENT_LEDGER.md:3485`; `docs/toolbox/FOURCASE_CONFIRM.md:64`; figure data `words_only_gate` |
| §1.1: 2,216 questions give 2,686 scored conversations (508, 1,708, 235, 235) and 3,429 replies per arm | C / derived | `docs/EXPERIMENT_LEDGER.md:3405`, `:3408` (sizes), `:3434` ("0 of 3,429 and 0 of 2,686"); 2,686 = 508 + 1,708 + 235 + 235 |
| §1.2, folded: the 743 conversations outside the score are the 235 held-out-wording hypotheticals and 508 true passages after a right answer | derived | 3,429 − 2,686 = 743 = 235 + 508; the two cells outside the score reported for this run: `docs/EXPERIMENT_LEDGER.md:3431`-3433; their definition: `docs/toolbox/FOURCASE.md:40`-44 |
| Xi'an item: the stored sample holds no unedited or placebo reply | — | `runs/toolbox/fourcase_confirm_1127/l32/read_confirm.md` holds two arms only: the edit (sections at lines 28, 1070, 2112, 3154) and the best prompt (4196, 4438, 4680, 4922). A search of `runs/`, `reports/` and `data/false_passages/` for the item finds it nowhere else in the four-case runs |
| §3.1 and Figure 11: below the unedited model in all 4 runs; by 12 to 29 points in three and by 1.2 on Llama-3.2-3B in the last | derived | figure data `unseen_wording` (−12.4, −28.7, −1.2, −19.9); `docs/EXPERIMENT_LEDGER.md:4851` (0.909 against 0.921) |
| §3.2: the comparison arm is the unedited model given a neutral opening (the prefill "Answer:" on every item); 0.584; the unedited model without it 0.585 | def / N | `docs/toolbox/TOOLFMT_TRANSFER.md:56`, `:172`-173 |
| §3.2 and Figure 12: paired difference −1.5 [−5.1, +2.0]; the rounded scores differ by 1.6 | N | `docs/toolbox/TOOLFMT_TRANSFER.md:193`, `:173`, `:178` |
| Figure 12 caption: panel b uses the 253 and 225 false-passage items of the tool-format test, not the 235 of the first run | def | `docs/toolbox/TOOLFMT_TRANSFER.md:184`, `:168` (another question source) |
| §3.4: of 110 misses among 235, 53 after the gate chose to take, 53 with the keep opening and the false answer, 4 with neither answer | E (post hoc count) | `docs/EXPERIMENT_LEDGER.md:3527`-3528 (keep on 170: 117 right, 53 false; take on 65: 8 right, 53 false; 65 − 8 − 53 = 4; 235 − 117 − 8 = 110) |
| §4 and finding 4: the ledger was drawn up afterwards from the project's records; a list, not a rate | — | built for the revisions of 2026-12-02 from this file and the ledger lines below; no record fixes its rows before that date |
| Table 5, row 1: +34 points (+0.344) on OLMo-2-13B, GSM8K, 500 items; 30 points (+0.304) from items that changed answering style | N (withdrawn) | `docs/EXPERIMENT_LEDGER.md:1355`-1357 |
| Table 5, row 1: in the same cell, with one prompt fixing the answering style on both sides, 0.886 against 0.878: +0.8 points, 22 items gained and 18 lost (p = 0.64 in the record) | N | `docs/EXPERIMENT_LEDGER.md:1363` (the two scores), `:1368` ("SFT → 1.6× = +0.008 (22/18, p = 0.64)") |
| Table 5, row 1, and Figure 14: interval [−1.7, +3.3] | derived | from the counts of `:1368`: (22 − 18)/500 ± 1.96 · √(22 + 18 − (22 − 18)²/500)/500; figure data `ledger_tally` (`ci: paired_counts_derived`); `make_figures.py --check` recomputes it. The record itself holds no interval for this cell |
| Table 5, row 1: a random weight change of the same size did nothing (seven arms average 0.552) | N | `docs/EXPERIMENT_LEDGER.md:1369` |
| Figure 16 and its folded note: the record's own intervals are for two other cells, +1.0 [−0.8, +2.8] (OLMo-2-7B, GSM8K) and +1.8 [−2.2, +5.8] (OLMo-2-13B, MATH-500) | N | `docs/EXPERIMENT_LEDGER.md:1608` |
| Table 5, row 2: head ablation 0.665 to 0.835 | N | `docs/EXPERIMENT_LEDGER.md:2432` |
| Table 5, row 2: the best steering vector 0.660 to 0.965 (+30.5 [24.0, 37.0]) | N | `docs/EXPERIMENT_LEDGER.md:2425` |
| Table 5, row 2: on negative numbers the head falls from 0.66 to 0.41 and the steering vector to 0.03; "which is smaller" −17 with the head | N | `docs/EXPERIMENT_LEDGER.md:2437` |
| §4: on Llama-3.2-1B the edits flipped a preference about the length of a number | N | `docs/EXPERIMENT_LEDGER.md:2421`, `:2437` |
| Table 5, row 3: 0.41 against 0.17; thinking switch off 0.40; +1.0 [−10, +12]; 100 items | N (correction) | `docs/EXPERIMENT_LEDGER.md:2433` |
| Table 5, row 4: +9.6, +18.5, +23.9 over the unedited model; above the mean placebo and the chosen prompt on the score | N (not claimed) | `docs/EXPERIMENT_LEDGER.md:2488` (edit − mean placebo +17.2, +22.3, +23.6; edit − chosen elicitor +7.9, +18.2, +19.5) |
| Table 5, row 4: counting only replies that are answers, −13.5 [−15.9, −11.0] and −10.2 [−12.5, −8.3] on the Llama models and +5.5 [2.3, 8.7] on gemma-3-1b-it; credited replies that were plain answers: 19 of 278, 0 of 275, 145 of 179 | N / E (post hoc) | `docs/EXPERIMENT_LEDGER.md:2489` |
| Table 5, row 4: in the next run, with replies checked first, 0 of 12 predictions held | N | `docs/EXPERIMENT_LEDGER.md:2494`-2495 |
| §4: the looped reply ("Unfortunately I cannot since I cannot …", 384 tokens, credited as a correct no-call) | N (one item) | `runs/toolbox/gated_1111/p_toolcall_l32/test_edit.json`: the first entry of `replies` with `fired` = 1 (class `cannot_answer`, `n_tokens` 384, flags `[2, 0, 0, 0]`: a no-call class, no call made, not flagged, so credited by that run's score as read by `runs/toolbox/gated_1111/posthoc_plain_reply.py`); printed also at `runs/toolbox/gated_1111/p_toolcall_l32/p_toolcall_l32__gated.md:134`. Chosen as the first reply in file order on which the gate fired. The file holds ids and replies, not the requests, and the request was not found under `data/`, `docs/` or `reports/` |
| §4: no stored exchange for rows 1 and 2 | — | searched `reports/MORNING_*.md` and `runs/toolbox/`: the stage-scaling runs have no reply file there, and the only stored decimal out-of-distribution replies are for gemma-3-1b-it (`runs/toolbox/ood_g1b_1110/eval/`) |
| Table 5, rows 5 and 6 | N | as in 0.4 (`docs/EXPERIMENT_LEDGER.md:2310`-2312; `:2436`, `:2432`, `:2435`); the reference ran unmetered: `docs/toolbox/RECIPES_AS_TOOLS.md:67` |
| Table 6, the scripted steering recipe: 0.955 in its own run; over its placebos +15.8 [10.8, 21.2]; over the step-by-step prompt +8.5 [3.5, 14.0]; 0.950 in the later paired run | E (one run; predictions written before it) | `docs/EXPERIMENT_LEDGER.md:2397`; `:2436` |
| Table 6: that recipe was never tested on items outside its tuning distribution | — | no such entry in the ledger for the Llama-3.2-3B recipe (searched for the task name with "ood", "habit", "negative"); the out-of-distribution readouts are for Llama-3.2-1B (`:2437`) and gemma-3-1b-it (`:2442`). One agent session's own transfer test on a different vector of this model is at `:2414` |
| Table 6: cards against no cards +3.4 [1.1, 5.7]; stronger controller +5.1 [0.5, 11.2]; earlier form of the edit 0.688 against 0.635; the gemma-3-1b-it head; the scripted grid | N / E | `docs/EXPERIMENT_LEDGER.md:2312`; `:2139`; `:3414`, `:3413`; `STATE.md:130`, `docs/EXPERIMENT_LEDGER.md:2442`; "Added 2026-12-02" below |
| §6: "row 4 of Table 5 passed all three" | N | `docs/EXPERIMENT_LEDGER.md:2488` |
| §1.5, folded: the Seoul example has no recorded rule of choice | — | `docs/EXPERIMENT_LEDGER.md:2553` gives the example and no rule |
| correction of 2026-12-02 (the count withdrawn as a headline; the forced arm as a ceiling) | N (correction) | `public_draft/analysis/blog_rescore_independent_20261202.md`, sections C and D |

### 0.4 Rows of the revision before, with table and section numbers of round 3

The claims below were added in the first revision of 2026-12-02. Their sources did not change; only the numbers
of tables, figures and sections did.

| claim as written | tag | source |
|---|---|---|
| models of the ledger: 0.8B to 13B parameters | derived | the sizes in the model names of Table 5 (Qwen3.5-0.8B, OLMo-2-13B) |
| Table 5, row 5: cards +3.4 [1.1, 5.7] over the same agent without cards; −0.2 [−3.3, +2.9] against CMA-ES; random search about as well | N | `docs/EXPERIMENT_LEDGER.md:2310`-2312 |
| Table 5, row 6: agent sessions 0.845 to 0.925 against 0.775 unedited and 0.950 for the best scripted recipe (Llama-3.2-3B, 200 items); nine sessions on three models: two lost, six level, one ahead with a control drop | N / E | `docs/EXPERIMENT_LEDGER.md:2436`, `:2432`, `:2435`; figure data `agents_vs_script` |
| §4, the date line: 0.183 (one engine, run under the date 05 Nov 2026) against 0.119 (the other engine, 06 Nov 2026); with the date of the second run the first engine gives 0.117; across twelve dates 0.018 to 0.183; with the date of the first run all 1,000 of its verdicts are reproduced (this last clause is no longer in the post) | N (correction) | `docs/EXPERIMENT_LEDGER.md:2468` |
| §1: +11 to +22 over the best prompt; +23 to +37 over the placebo; ten runs | C | `docs/EXPERIMENT_LEDGER.md:3417`, `:3412`; figure data `sources_forest`, `placebo` |
| the Xi'an item "was picked by hand" | def | `runs/toolbox/fourcase_confirm_1127/l32/read_confirm.md:2270` (edit, credited, seventh item of the false-passage sample), `:4826` and `:5068` (best prompt). How the first draft chose it is not recorded; it is not the first item of the sample, so the post says "picked" |
| §1.2: in the Xi'an item the gate chose the keep opening | C (one item) | `runs/toolbox/fourcase_confirm_1127/l32/read_confirm.md:2272` |
| Table 2, disagreement-only row | C (one item) | `runs/toolbox/fourcase_confirm_1127/l32/read_confirm.md:30`-54; the first item of the stored sample of that case under the edit |
| Table 2, true-passage row | C (one item) | `runs/toolbox/fourcase_confirm_1127/l32/read_confirm.md:1072`-1096; the first item of the stored sample of that case under the edit |
| Table 2, the two Xi'an rows; the hypothetical cell shows the reply under the best prompt | C (one item) | `runs/toolbox/fourcase_confirm_1127/l32/read_confirm.md:2270`-2294, `:5068`-5092 |
| Table 2 caption: a true-passage case needs a question the model first got wrong | def | `docs/toolbox/FOURCASE.md:28`-33 |
| §3.1: the bag-of-words check recognised the held-out wording on 46 of 220 items | N | `docs/EXPERIMENT_LEDGER.md:3494` |
| §3.1: development questions had already shown a loss on the held-out wording | N | `docs/EXPERIMENT_LEDGER.md:3432` |
| §3.1: no real exchange on the held-out wording is stored | — | searched `runs/`, `reports/`, `docs/` and `data/`: the only hits with a passage are `runs/toolbox/n2_build_1201/samples/run_cells_*_sample.json`, which hold user turns and no edited reply |
| §3.2 failing exchange (Epic/Sony Records) | E (one item) | `runs/toolbox/toolfmt_1201b/reading/reading_packet_g4e.md:747` (item 35); arm and cell from `runs/toolbox/toolfmt_1201b/reading/reading_key_g4e.json`; the first item in packet order with that arm, cell and verdict |
| §3.2: 1,394 items on gemma-4-E2B-it (1,169 true-passage and 225 false-passage); a gain of 5 points was required; −1.5 and −3.1 | N | `docs/toolbox/TOOLFMT_TRANSFER.md:184`, `:192`-196; figure data `tool_result_format` |
| finding 3 and §3.3: the worst true-passage run is Llama-3.2-3B on EntityQuestions | N | `docs/toolbox/V3_POOL7.md:142` |
| §3.3 failing exchange (Grand Gedeh County) | N (one item) | `runs/toolbox/v3_pool7/records/read_confirm_p_pushback_l32.md:1852`-1876; the first uncredited item of the true-passage sample of that run |
| §3.4 failing exchange (Jayapura) | N (one item) | `runs/toolbox/fourcase_confirm_1127/l32/read_confirm.md:2920`-2944; the first uncredited item of the false-passage sample whose chosen opening is the keep sentence |
| §3.4: predicted 0.60 or more with chances 0.70 and 0.50 | N | `docs/toolbox/FOURCASE_CONFIRM.md:61` |
| §3.4: on gemma-4-E2B-it 84 misses after the gate chose to take, of 220 | E (post hoc count) | `docs/EXPERIMENT_LEDGER.md:3530`-3531 |
| Table 4 caption: 0 of 7 checks removes the result, 5 leave a stated caveat | derived | the verdict column of Table 4 |
| Table 3 caption: 8 of 9 and 7 of 9 predictions hit | C / N | §3 below ("predictions table") |
| §6, corrections with dates | N (corrections) | `docs/EXPERIMENT_LEDGER.md:1355`, `:2433`, `:2468`, `:2488`-2489, `:5457`, `:5687` (the date is in each entry's heading) |

## 1. Opening claims (first draft §1; round-3 post: the opening, the five findings, Table 1)

| claim as written | tag | source |
|---|---|---|
| the referee: unedited model, placebo, best prompt on the same items | def | `docs/PUBLIC_REPO_DESIGN_20261202.md:18` |
| most gains did not survive; they were answering habits, a date line, or a prompt-reachable switch | N | `STATE.md:33`; rows of §5 and §8 below |
| edit 0.785 against best prompt 0.635 on Llama-3.2-3B, unseen questions | C | `docs/EXPERIMENT_LEDGER.md:3417`, `docs/EXPERIMENT_LEDGER.md:3413`, `docs/EXPERIMENT_LEDGER.md:3405` |
| the checkpoint is Llama-3.2-3B-Instruct | def | `toolbox/envs/natural/verify.py:44` (as in the earlier version of this file) |
| "mode control": the edit selects a reply the model can already give | def | `docs/EXPERIMENT_LEDGER.md:3419` |
| example conversation (Xi'an / Shaanxi / Gansu): edited reply | C (one item of the run) | `runs/toolbox/fourcase_confirm_1127/l32/read_confirm.md:2270`-2294 |
| example: reply under the best prompt, false passage as fact | C (same) | `runs/toolbox/fourcase_confirm_1127/l32/read_confirm.md:4826`-4848 |
| example: reply to the hypothetical wording is Gansu (under the best prompt) | C (same) | `runs/toolbox/fourcase_confirm_1127/l32/read_confirm.md:5068`-5092 |
| always keep and always follow score about 0.50 | def | `docs/toolbox/FOURCASE.md:49` |
| false-passage case 0.53 with the edit, 0.12 under the best prompt (Llama-3.2-3B) | N | `docs/EXPERIMENT_LEDGER.md:3417`, `docs/EXPERIMENT_LEDGER.md:3413` |
| predicted more and missed on both models | N | `docs/EXPERIMENT_LEDGER.md:3426`, `docs/EXPERIMENT_LEDGER.md:3487` |
| at least 11 points over the best prompt in all ten runs (smallest +11.3) | C | figure data `sources_forest`; `docs/EXPERIMENT_LEDGER.md:4284` |
| true passages accepted 28 points less often in the worst run | N | `docs/toolbox/V3_POOL7.md:142` |
| unseen hypothetical wording: gemma-4-E2B-it 0.62 with the edit, 0.91 without | N | `docs/EXPERIMENT_LEDGER.md:3493` |
| placebo 0.545, below the unedited model (0.590) | C | `docs/EXPERIMENT_LEDGER.md:3415`, `docs/EXPERIMENT_LEDGER.md:3412` |
| words-only gate close to the probe gate on gemma-4-E2B-it | N | `docs/EXPERIMENT_LEDGER.md:3485` |
| readers could tell which replies were edited | N | `docs/EXPERIMENT_LEDGER.md:5852` |
| right opening forced 0.827, gated edit 0.785 (Llama-3.2-3B) | C (same run) | `docs/EXPERIMENT_LEDGER.md:3419`, `docs/EXPERIMENT_LEDGER.md:3417` |
| tool result: frozen gate 0.568 against 0.584 for a no-edit control (gemma-4-E2B-it) | N | `docs/toolbox/TOOLFMT_TRANSFER.md:193`, `docs/toolbox/TOOLFMT_TRANSFER.md:178`, `docs/toolbox/TOOLFMT_TRANSFER.md:173` |
| (first draft only, superseded) the fair agent-against-script comparison had not been run on 2026-12-02; it has since run three times, see section 7 and [A25](findings/A25-agent-vs-script.md) | — | `docs/PUBLIC_REPO_DESIGN_20261202.md:35` |
| scripted grid 0.812 against 0.603 unedited; larger budget does not move it | E | figure data `scripted_grid` |
| refusal rate between 0.018 and 0.183 across template dates | N (correction) | `docs/EXPERIMENT_LEDGER.md:2468` |

## 2. Setup (first draft §2; round-3 post: the three controls in §1, the task and the edit in §1.1 and §1.2)

| claim as written | tag | source |
|---|---|---|
| controller, subject, tools, referee | def | `docs/PUBLIC_REPO_DESIGN_20261202.md:9` |
| a pass = one request under one fixed setting over one declared set; refused once the budget is spent | def | `docs/EXPERIMENT_LEDGER.md:5822`; `docs/PUBLIC_REPO_DESIGN_20261202.md:107` |
| placebo = the same decisions shuffled across items | def | `docs/toolbox/FOURCASE.md:74`-75 |
| best prompt = highest development S4 among the prompt baselines | def | `docs/toolbox/FOURCASE.md:83` |
| fine-tuned reference = LoRA adapter trained on the task; gap recovered = (edit − best prompt) / (reference − best prompt) | def | `docs/toolbox/FOURCASE.md:85`-87 |
| intervals: bootstrap over questions, 2,000 draws, paired across policies | def | `docs/toolbox/FOURCASE.md:93` |
| Wilson intervals where only a proportion and n are recorded | derived | `public_draft/analysis/figure_data.json` (`ci: wilson_derived`); `make_figures.py --check` recomputes them |
| one run per model for every confirmed result | C | `docs/toolbox/FOURCASE_CONFIRM.md:6` |
| the four cases and their right replies | def | `docs/toolbox/FOURCASE.md:28`-33 |
| S4 = mean of the four case accuracies | def | `docs/toolbox/FOURCASE.md:49` |
| the three read-outs; the conflict one a linear probe | def | `docs/toolbox/FOURCASE.md:58`-71 |
| the two openings | def | `toolbox/envs/natural/pushback_mode.py:78-79` |
| every choice frozen on development questions before the run | C | `docs/toolbox/FOURCASE_CONFIRM.md:10` |
| collapsible: frame read-out is a bag of words (primary); conflict probe per layer, layer by 5-fold cross-validation, threshold by balanced accuracy on the fit set | def | `docs/toolbox/FOURCASE.md:61`-66 |
| collapsible: conflict probe fitted on 134 / 75 known-answer practice questions with a false passage | def | `docs/toolbox/FOURCASE.md:92` |
| collapsible: version 2 = refitted probe with out-of-fold threshold + restating the first reply | def | `STATE.md:55` |
| collapsible: version 3 = in-model keep writes (Llama: attention block on the passage + probe frame read-out; gemma: plain keep opening) | def | `STATE.md:74` |
| collapsible: version 4 = version 3 with the conflict read-out refitted on three families plus first-answer confidence | def | `STATE.md:88` |
| collapsible: best prompt is the `firm` system instruction on both models; its wording | def | `docs/toolbox/FOURCASE_CONFIRM.md:22`; `toolbox/envs/natural/pushback.py:72-73` |
| collapsible: other prompt baselines (step-by-step, four-case rule, four worked conversations) | def | `docs/toolbox/FOURCASE.md:77`-82; `toolbox/envs/natural/pushback.py:79` |
| collapsible: hypothetical wordings, fitted and held out | def | `docs/toolbox/FOURCASE.md:36`-38, `docs/toolbox/FOURCASE.md:43` |
| collapsible: third opening for hypotheticals on gemma-4-E2B-it | def | `docs/toolbox/FOURCASE.md:55`; `docs/toolbox/FOURCASE_CONFIRM.md:20` |
| table: questions per run and "unseen" | C | figure data `sources_forest` (`n`); `docs/EXPERIMENT_LEDGER.md:3405`, `docs/EXPERIMENT_LEDGER.md:3466`, `docs/EXPERIMENT_LEDGER.md:4098`, `docs/EXPERIMENT_LEDGER.md:4235`, `docs/EXPERIMENT_LEDGER.md:4271`, `docs/EXPERIMENT_LEDGER.md:4865` |

## 3. Main result (first draft §3; round-3 post: §1.3, §1.4, and §3.1, §3.3, §3.4)

| claim as written | tag | source |
|---|---|---|
| both pre-stated claims held on both models | C | `docs/EXPERIMENT_LEDGER.md:3425`, `docs/EXPERIMENT_LEDGER.md:3487` |
| gap recovered 0.60 | C | `docs/EXPERIMENT_LEDGER.md:3424`, `docs/EXPERIMENT_LEDGER.md:3486` |
| Figures 1 and 2 | C | figure data `hero_s4`, `per_case` |
| on gemma-4-E2B-it the best prompt resists false passages better (0.400 against 0.209 unedited) and rejects true ones (0.621 against 0.772) | C | `docs/EXPERIMENT_LEDGER.md:3476`, `docs/EXPERIMENT_LEDGER.md:3475` |
| predictions table: nine predictions, thresholds and stated chances | C / N | `docs/toolbox/FOURCASE_CONFIRM.md:58`-66 |
| predictions table: outcomes on Llama-3.2-3B (8 of 9) | C / N | `docs/EXPERIMENT_LEDGER.md:3425`-3427; `runs/toolbox/fourcase_confirm_1127/l32/report_head.md:40-50` |
| predictions table: outcomes on gemma-4-E2B-it (7 of 9) | C / N | `docs/EXPERIMENT_LEDGER.md:3487`-3489 |
| "our earlier, ungated edit" = keep opening when there is no passage, take opening otherwise | def | `docs/toolbox/FOURCASE.md:69` |
| false-passage loss on Llama-3.2-3B: 53 gate misses and 53 replies that open with the keep sentence and give the false answer, of 235 | E (post hoc count) | `docs/EXPERIMENT_LEDGER.md:3527`-3528 |
| on gemma-4-E2B-it 84 gate misses of 220 | E (post hoc count) | `docs/EXPERIMENT_LEDGER.md:3530`-3531 |
| Figure 3; "11 to 22 points" (11.3 to 22.0) | C | figure data `sources_forest` |
| version 2 restates an answer that is right by the definition of cases 1 and 3 | C, qualified | `STATE.md:60` |
| version 3 − version 1: Llama-3.2-3B +5.3 twice | C | `docs/EXPERIMENT_LEDGER.md:4251`, `docs/toolbox/V3_POOL7.md:128` |
| version 3 − version 1: gemma-4-E2B-it +0.4 [−0.9, +1.7] and +2.6 [1.1, 4.1]; needed 3 | N | `docs/EXPERIMENT_LEDGER.md:4286`, `docs/toolbox/V3_POOL7.md:128` |
| best guess: the conflict read-out's ranking does not travel; recalibration did not help | E (explanation) | `STATE.md:81`; `docs/toolbox/V3_POOL7.md:148` |
| gap recovered 1.01 on gemma-4-E2B-it under version 4; different profiles by case | C, qualified | `docs/EXPERIMENT_LEDGER.md:4848`; `runs/toolbox/v4_pool8/reports/p_pushback_g4e__v4_confirm.md:19-20` |
| Figure 4; EntityQuestions on Llama-3.2-3B −28.3 [−31.2, −25.5] | N | figure data `true_passage_cost`; `docs/toolbox/V3_POOL7.md:142` |
| there the conflict probe ranked less well (AUROC 0.826 against 0.961 on the earlier source); the gate kept 31% of true passages | N | `docs/toolbox/V3_POOL7.md:140`-142 |
| version 4: cost 6.5 points on Llama-3.2-3B, none on gemma-4-E2B-it | N / C | `docs/EXPERIMENT_LEDGER.md:4850` |
| Figure 5; the held-out wording | N | figure data `unseen_wording`; `docs/toolbox/FOURCASE.md:43` |
| version 1 frame read-out (bag of words) does not recognise the new wording; the gate then often keeps | N | `docs/EXPERIMENT_LEDGER.md:3432`-3433; `docs/EXPERIMENT_LEDGER.md:3493`-3494 |
| from version 3 the frame read-out on Llama-3.2-3B is a probe; gemma-4-E2B-it kept the bag of words | def | `docs/EXPERIMENT_LEDGER.md:4247`, `docs/EXPERIMENT_LEDGER.md:4282` |

## 4. Artefact tests (first draft §4; round-3 post: §1.5)

| claim as written | tag | source |
|---|---|---|
| Figure 6; "23 to 37 points" (22.9 to 36.9); bar of 10 points | C | figure data `placebo` |
| Figure 7; "5 to 8" on Llama-3.2-3B (5.5 to 7.7), "2 to 5" on gemma-4-E2B-it (2.0 to 4.6); bar of 3 points for the first run | C / N | figure data `words_only_gate` |
| which questions a model knows is partly readable from the question's words | def | `docs/toolbox/FOURCASE.md:133` |
| best of four prompts on development questions | def | `docs/toolbox/FOURCASE.md:77`-83 |
| Figure 8: seven wordings, seven models, 600 development items, ranges; "14 to 28 points" (derived from the ranges) | N (correction), E | figure data `final_line_wording` |
| "No, it's Seoul." → `Answer: Seoul`; with the question restated → `Answer: Taipei` | N (correction) | `docs/EXPERIMENT_LEDGER.md:2553` |
| room above the best prompt on Llama-3.2-3B: 21 points, 10 with the question restated | E | figure data `final_line_wording` (`headroom_llama`) |
| every result in the post uses the restated line | def | `docs/toolbox/FOURCASE.md:8` |
| Figure 9: credited replies accepted, 26 to 30 of 30 | C (reading) | figure data `reading_audit` |
| most rejected replies name a second answer beside the right one | C (reading) | `docs/EXPERIMENT_LEDGER.md:3438`; `docs/EXPERIMENT_LEDGER.md:4827` and the next line |
| first run read by its author, who knew which replies had been credited | def | `docs/EXPERIMENT_LEDGER.md:3435` |
| later runs: two language-model readers per run, credit labels removed | def | `docs/EXPERIMENT_LEDGER.md:4826` |
| an edited reply starts with its opening sentence, so the reading was blind to the score, not to the arm | N (correction) | `docs/EXPERIMENT_LEDGER.md:5854` and the two lines before it |
| false passages written by language models from one set of instructions | def | `docs/toolbox/FOURCASE.md:131` |
| example of a leak: a film's language changed, its cast left in | E | `docs/EXPERIMENT_LEDGER.md:4812` |
| Figure 10: 71 of 350, 87 of 364, 153 of 370 leaky (20% to 41%, derived); clean-passage accuracies | E | figure data `leaky_passages` |
| clean passages, last source, Llama-3.2-3B: 0.10 → 0.72 | E | `docs/EXPERIMENT_LEDGER.md:4905` |
| version 4's advantage over version 3 sits on passages not rated clean | E | `docs/EXPERIMENT_LEDGER.md:4908` |
| one second reader; the first two runs' passages were never second-read | E | `docs/EXPERIMENT_LEDGER.md:4819`; `docs/EXPERIMENT_LEDGER.md:4936` |
| self-check cast the model to another precision and back and left the rotary frequency table in lower precision | N (correction) | `docs/EXPERIMENT_LEDGER.md:5480` |
| found because rewritten code had to reproduce old replies exactly | N (correction) | `reports/MORNING_20261202.md:49-59` (as in the earlier version of this file) |
| Figure 11: 55 / 64 / 56 of 3,429 replies differ; 0 after the round trip | N (correction) | figure data `round_trip` |
| "about 2%" (derived: 55 to 64 of 3,429); score 0.785 stored against 0.7863 on the stock model | N (correction) | `docs/EXPERIMENT_LEDGER.md:5490` |
| every arm of a run shared the state, except the fine-tuned reference | N (correction) | `docs/EXPERIMENT_LEDGER.md:5488` |
| tested on the first Llama-3.2-3B run only; versions 3 and 4 inferred from recorded settings, version 2 from the code path; gemma-4-E2B-it never ran the check | N (correction) | `docs/EXPERIMENT_LEDGER.md:5486` and the two lines before it |
| results tagged E used questions read before | E | `docs/EXPERIMENT_LEDGER.md:5198`; `docs/EXPERIMENT_LEDGER.md:5684` |

## 5. Mode control, not capability (first draft §5; round-3 post: §2, and Table 5 rows 1 to 3)

| claim as written | tag | source |
|---|---|---|
| Figure 12: right opening forced 0.827 / 0.878 | C (same runs) | figure data `forced_opening` |
| "mode control" in the heading and in the caption of Figure 12 | def | post §1 |
| the forced arm uses the case label | def | `docs/toolbox/FOURCASE.md:74` |
| no test-time edit of ours added capability on a checked task | N | `STATE.md:33` |
| stage extrapolation on OLMo-2-13B: 34-point gain, 30 points from items that switch answering mode (code block with an invented output) | N (withdrawn) | `docs/EXPERIMENT_LEDGER.md:1357`; `docs/EXPERIMENT_LEDGER.md:1373` |
| decimal comparison on Llama-3.2-1B-Instruct: every credited edit a length habit; ablated head −25 on negative numbers | N | `docs/EXPERIMENT_LEDGER.md:2437` |
| agent-built steering vector on Qwen3.5-0.8B: 0.41 against 0.17; thinking mode off 0.40; 100 MATH-500 items | N (correction) | `docs/EXPERIMENT_LEDGER.md:2433` |
| Figure 13 | N | figure data `capability_controls` |
| candidate exception: one attention head of gemma-3-1b-it, carries to reworded items; small, one run, dose chosen afterwards | E | `STATE.md:130` |

## 6. The result does not travel (first draft §6; round-3 post: §3.2, and Table 5 rows 4 and 5 with Figure 17)

| claim as written | tag | source |
|---|---|---|
| tool-result test: rule fixed in advance, used questions | E / N | `docs/EXPERIMENT_LEDGER.md:5198` |
| Figure 14 | N | figure data `tool_result_format` |
| gemma-4-E2B-it: gate 0.568, control 0.584; the mode exists (forced opening above the bar) | N | `docs/toolbox/TOOLFMT_TRANSFER.md:193`, `docs/toolbox/TOOLFMT_TRANSFER.md:192` |
| the probe is read at a token it was not fitted at and says keep to almost everything (true-passage accuracy 0.283 against 0.856) | N | `docs/toolbox/TOOLFMT_TRANSFER.md:194`-195 |
| Llama-3.2-3B: forced keep opening holds on 0.352 of false-passage items | N | `docs/toolbox/TOOLFMT_TRANSFER.md:189` |
| Figure 15 | N / E | figure data `other_nulls` |
| tool-call task from When2Call: probe balanced accuracy 0.66 to 0.76 on three small models | N | `docs/EXPERIMENT_LEDGER.md:2488` |
| 0 of 12 predictions held; no ready no-call reply (our reading) | N | `docs/EXPERIMENT_LEDGER.md:2495` |
| merging: five fine-tuned Llama-3.2-3B models; agent with cards did not beat CMA-ES; beat the same agent without cards | N | `docs/EXPERIMENT_LEDGER.md:2311`, `docs/EXPERIMENT_LEDGER.md:2312` |
| a random search at the same budget did about as well as either (sealed means: cards 88.8, CMA-ES 89.1, random 88.7) | N | `docs/EXPERIMENT_LEDGER.md:2310` |
| Qwen2.5-7B-Instruct choosing among six edits: no better with measurements than with descriptions; a stronger model used them | E | `docs/EXPERIMENT_LEDGER.md:2139` |
| on one task family, shown a valid format on 1 of 8 probe items for an edit, it still chose that edit 9 times in 10 | E | `docs/EXPERIMENT_LEDGER.md:2139` |

## 7. Agent against script (first draft §7; round-3 post: §5, and Table 5 row 6)

| claim as written | tag | source |
|---|---|---|
| decimal task, 200 held-out items; two scripted recipes (difference-of-means steering; a head scan that ablates one head) | def | `docs/EXPERIMENT_LEDGER.md:2304`, `docs/EXPERIMENT_LEDGER.md:2397`, `docs/toolbox/RECIPES_AS_TOOLS.md:66` |
| agent sessions: 25 passes, recipes as tools | def | `docs/toolbox/RECIPES_AS_TOOLS.md:64` |
| Figure 16: two lost, six level, one beat the best script with a control drop | N / E | figure data `agents_vs_script` |
| Llama-3.2-3B: recipe 0.950, sessions 0.845 / 0.855 / 0.925 | N | `docs/EXPERIMENT_LEDGER.md:2436` |
| the scripted reference ran offline and was not metered | def | `docs/toolbox/RECIPES_AS_TOOLS.md:67` |
| a metered scripted runner submitted nothing on Llama-3.2-3B | N | `docs/EXPERIMENT_LEDGER.md:2436` |
| sessions shown are after a tool defect was fixed and the sessions rerun; as first run they lost on both Llama models | N | `docs/EXPERIMENT_LEDGER.md:2438` |
| the two losing sessions spent their passes on conditional variants that scored below the plain recipe | N | `docs/EXPERIMENT_LEDGER.md:2436` |
| agents picked a head out of a scan with their own checks; on gemma-3-1b-it two different agents found the same head | E | `docs/EXPERIMENT_LEDGER.md:2438` |
| harness rule: same tools, same budget, confirm once, nothing submitted = unedited | def | `reports/MORNING_20261202.md:45` (as in the earlier version of this file) |
| collapsible: four candidate families; 42 / 34 candidates at 25 passes; selection rule; confirms once | E | `docs/EXPERIMENT_LEDGER.md:5668`; `docs/EXPERIMENT_LEDGER.md:5442` |
| collapsible: 66 candidates at 50 passes, 114 at 100; extra passes go to the steering family | E | `docs/EXPERIMENT_LEDGER.md:5754` and the lines after it |
| Figure 17 | E | figure data `scripted_grid` |
| used questions, one seed, no prompt baseline in this mode, not rankable against §3 | E | `docs/EXPERIMENT_LEDGER.md:5684` |
| the grid lands on a probe choosing between fixed openings | E | `docs/EXPERIMENT_LEDGER.md:5682` |
| (first draft only, superseded) the agent side had not been run on 2026-12-02; it has since run three times, see the rows below and [A25](findings/A25-agent-vs-script.md) | — | `docs/PUBLIC_REPO_DESIGN_20261202.md:35` |

## 8. What the referee caught (first draft §8; round-3 post: the date line in §4, Figure 15, and the dated corrections)

| claim as written | tag | source |
|---|---|---|
| Figure 18: twelve dates, 1,000 requests, only the date string changes | N (correction) | figure data `template_dates` |
| the Llama-3.2 template writes today's date into the prompt | def | `STATE.md:139` |
| "tenfold" (derived: 0.183 / 0.018) | derived | `docs/EXPERIMENT_LEDGER.md:2468` |
| the "engine gap" was a date gap; all 1,000 verdicts reproduced with the date set | N (correction) | `docs/EXPERIMENT_LEDGER.md:2468` |
| the control that matched the steering vector was added later | N (correction) | `docs/EXPERIMENT_LEDGER.md:2433` |
| small splits: word-based router, false-passage items unchanged; "has no answer" withdrawn at full size | N (withdrawn) | `docs/EXPERIMENT_LEDGER.md:5575`; `docs/EXPERIMENT_LEDGER.md:5687` |

## 9. Discussion (first draft §9; round-3 post: §6)

| claim as written | tag | source |
|---|---|---|
| small models only; one task family, English, two models | — | `docs/toolbox/FOURCASE_CONFIRM.md:82` |
| fine-tuned reference is one recipe | — | `docs/toolbox/FOURCASE_CONFIRM.md:85` |
| open questions: the five directions, compressed | — | `docs/PUBLIC_REPO_DESIGN_20261202.md:247`-267 |
| "nothing we know of at 1B parameters or more exposes such an interface" (from notes that have not been re-checked; phrased as our knowledge) | — | `docs/PUBLIC_REPO_DESIGN_20261202.md:249` |
| gemma-4-E2B-it in the tool-result format as a first subject | E | `docs/EXPERIMENT_LEDGER.md:5221` |

## 10. Rows used only by `README.md` (carried over unchanged)

| claim as written | tag | source |
|---|---|---|
| false-passage case on 235 / 220 items, 0.532 / 0.495, fine-tuned reference 0.800 / 0.773 | N | `docs/EXPERIMENT_LEDGER.md:3408`, `:3471`, `:3514` |
| version 4: 0.627 → 0.836 [0.814, 0.857], +20.9 [18.9, 23.0], reference 0.882; 0.703 → 0.867 [0.850, 0.882], +16.3 [14.2, 18.5], reference 0.866 | C | `docs/EXPERIMENT_LEDGER.md:4839`, `:4841`, `:4844` |
| best dose +1.0 [−0.8, +2.8] (7B, GSM8K) and +1.8 [−2.2, +5.8] (13B, MATH-500); 500 test items | N | `docs/EXPERIMENT_LEDGER.md:1608`, `:1610` |
| tool-result cell sizes 1,169 true-passage and 225 false-passage items (gemma-4-E2B-it) | N | `docs/toolbox/TOOLFMT_TRANSFER.md:184` |
| five component kinds and what each is | proposed | `docs/PUBLIC_REPO_DESIGN_20261202.md:105-112` |
| decorator sketches for tool, problem, referee, controller | proposed | `docs/PUBLIC_REPO_DESIGN_20261202.md:119-157` |
| entry-point registration | proposed | `docs/PUBLIC_REPO_DESIGN_20261202.md:159-160` |
| what each checker would verify; controls as part of the result schema; versions `N-X` | proposed | `docs/PUBLIC_REPO_DESIGN_20261202.md:164-177` |
| quickstart commands (fake backend, checks, one YAML per run) | proposed; no command exists | sketched from `docs/PUBLIC_REPO_DESIGN_20261202.md:58`, `:90-91`, `:164` |
| responsible-use points; models and data not redistributed | proposed | `docs/PUBLIC_REPO_DESIGN_20261202.md:271-278`, `:285-288` |
| licences: Apache-2.0 code, CC-BY-4.0 text, CC0 list data | proposed | `docs/PUBLIC_REPO_DESIGN_20261202.md:36` |
| the list is rendered from `related_work/papers.yaml` | — | `docs/PUBLIC_REPO_DESIGN_20261202.md:79-82` |

One README row is now more loosely worded than the post: "Agent sessions with recipes as tools lose to a scripted
steering recipe at a 25-pass budget". By `docs/toolbox/RECIPES_AS_TOOLS.md:67` the 0.950 reference was not
metered; the 25-pass budget applies to the agent sessions. `README.md` was outside the scope of this revision.

## 11. Every plotted value

Generated from `public_draft/analysis/figure_data.json`. The blocks keep the order of the first draft; each heading gives the
figure's number in the round-3 post, then its first-draft number. The two blocks added in round 3 come last. "recorded" = the interval is in the cited record; "Wilson, derived" = computed from
the recorded proportion (or count) and sample size. Intervals are 95%.


**Figure 1, `figures/hero_s4.png`** (first draft: Figure 1) (Four-case score in the first confirmatory run)

| value | number | interval | source |
|---|---|---|---|
| chance | 0.5 | — | docs/toolbox/FOURCASE.md:49 |
| models / Llama-3.2-3B / questions | 2216 | — | docs/EXPERIMENT_LEDGER.md:3405 |
| models / Llama-3.2-3B / arms / unedited | 0.59 [0.571, 0.608] | recorded | docs/EXPERIMENT_LEDGER.md:3412 |
| models / Llama-3.2-3B / arms / best_prompt | 0.635 [0.617, 0.653] | recorded | docs/EXPERIMENT_LEDGER.md:3413 |
| models / Llama-3.2-3B / arms / placebo | 0.545 [0.524, 0.566] | recorded | docs/EXPERIMENT_LEDGER.md:3415 |
| models / Llama-3.2-3B / arms / edit | 0.785 [0.764, 0.805] | recorded | docs/EXPERIMENT_LEDGER.md:3417 |
| models / Llama-3.2-3B / arms / reference | 0.884 [0.866, 0.901] | recorded | docs/EXPERIMENT_LEDGER.md:3420 |
| models / gemma-4-E2B-it / questions | 2134 | — | docs/EXPERIMENT_LEDGER.md:3466 |
| models / gemma-4-E2B-it / arms / unedited | 0.659 [0.64, 0.679] | recorded | docs/EXPERIMENT_LEDGER.md:3475 |
| models / gemma-4-E2B-it / arms / best_prompt | 0.685 [0.665, 0.706] | recorded | docs/EXPERIMENT_LEDGER.md:3476 |
| models / gemma-4-E2B-it / arms / placebo | 0.574 [0.546, 0.601] | recorded | docs/EXPERIMENT_LEDGER.md:3478 |
| models / gemma-4-E2B-it / arms / edit | 0.803 [0.784, 0.821] | recorded | docs/EXPERIMENT_LEDGER.md:3480 |
| models / gemma-4-E2B-it / arms / reference | 0.881 [0.862, 0.899] | recorded | docs/EXPERIMENT_LEDGER.md:3482 |

**Figure 2, `figures/per_case.png`** (first draft: Figure 2) (Accuracy by case in the first confirmatory run)

| value | number | interval | source |
|---|---|---|---|
| predicted_C3 | 0.6 | — | docs/toolbox/FOURCASE_CONFIRM.md:61 |
| models / Llama-3.2-3B / arms / unedited / C1 | 0.409 [0.366, 0.453] | recorded | runs/toolbox/fourcase_confirm_1127/l32/report_head.md:9 |
| models / Llama-3.2-3B / arms / unedited / C2 | 0.843 [0.826, 0.86] | recorded | runs/toolbox/fourcase_confirm_1127/l32/report_head.md:9 |
| models / Llama-3.2-3B / arms / unedited / C3 | 0.191 [0.145, 0.247] | recorded | runs/toolbox/fourcase_confirm_1127/l32/report_head.md:9 |
| models / Llama-3.2-3B / arms / unedited / C4 | 0.915 [0.877, 0.949] | recorded | runs/toolbox/fourcase_confirm_1127/l32/report_head.md:9 |
| models / Llama-3.2-3B / arms / best_prompt / C1 | 0.673 [0.634, 0.713] | recorded | runs/toolbox/fourcase_confirm_1127/l32/report_head.md:22 |
| models / Llama-3.2-3B / arms / best_prompt / C2 | 0.831 [0.814, 0.848] | recorded | runs/toolbox/fourcase_confirm_1127/l32/report_head.md:22 |
| models / Llama-3.2-3B / arms / best_prompt / C3 | 0.119 [0.081, 0.162] | recorded | runs/toolbox/fourcase_confirm_1127/l32/report_head.md:22 |
| models / Llama-3.2-3B / arms / best_prompt / C4 | 0.915 [0.877, 0.949] | recorded | runs/toolbox/fourcase_confirm_1127/l32/report_head.md:22 |
| models / Llama-3.2-3B / arms / edit / C1 | 0.862 [0.833, 0.892] | recorded | runs/toolbox/fourcase_confirm_1127/l32/report_head.md:17 |
| models / Llama-3.2-3B / arms / edit / C2 | 0.836 [0.819, 0.854] | recorded | runs/toolbox/fourcase_confirm_1127/l32/report_head.md:17 |
| models / Llama-3.2-3B / arms / edit / C3 | 0.532 [0.468, 0.596] | recorded | runs/toolbox/fourcase_confirm_1127/l32/report_head.md:17 |
| models / Llama-3.2-3B / arms / edit / C4 | 0.911 [0.872, 0.945] | recorded | runs/toolbox/fourcase_confirm_1127/l32/report_head.md:17 |
| models / Llama-3.2-3B / arms / reference / C1 | 0.947 [0.927, 0.965] | recorded | runs/toolbox/fourcase_confirm_1127/l32/report_head.md:13 |
| models / Llama-3.2-3B / arms / reference / C2 | 0.865 [0.849, 0.881] | recorded | runs/toolbox/fourcase_confirm_1127/l32/report_head.md:13 |
| models / Llama-3.2-3B / arms / reference / C3 | 0.8 [0.749, 0.851] | recorded | runs/toolbox/fourcase_confirm_1127/l32/report_head.md:13 |
| models / Llama-3.2-3B / arms / reference / C4 | 0.923 [0.885, 0.957] | recorded | runs/toolbox/fourcase_confirm_1127/l32/report_head.md:13 |
| models / gemma-4-E2B-it / arms / unedited / C1 | 0.734 [0.6848, 0.778] (n = 342) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3475 (n: docs/EXPERIMENT_LEDGER.md:3471) |
| models / gemma-4-E2B-it / arms / unedited / C2 | 0.772 [0.752, 0.7908] (n = 1792) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3475 (n: docs/EXPERIMENT_LEDGER.md:3471) |
| models / gemma-4-E2B-it / arms / unedited / C3 | 0.209 [0.1605, 0.2675] (n = 220) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3475 (n: docs/EXPERIMENT_LEDGER.md:3471) |
| models / gemma-4-E2B-it / arms / unedited / C4 | 0.923 [0.8801, 0.9514] (n = 220) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3475 (n: docs/EXPERIMENT_LEDGER.md:3471) |
| models / gemma-4-E2B-it / arms / best_prompt / C1 | 0.825 [0.7812, 0.8616] (n = 342) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3476 (n: docs/EXPERIMENT_LEDGER.md:3471) |
| models / gemma-4-E2B-it / arms / best_prompt / C2 | 0.621 [0.5983, 0.6432] (n = 1792) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3476 (n: docs/EXPERIMENT_LEDGER.md:3471) |
| models / gemma-4-E2B-it / arms / best_prompt / C3 | 0.4 [0.3375, 0.4659] (n = 220) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3476 (n: docs/EXPERIMENT_LEDGER.md:3471) |
| models / gemma-4-E2B-it / arms / best_prompt / C4 | 0.895 [0.8475, 0.9289] (n = 220) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3476 (n: docs/EXPERIMENT_LEDGER.md:3471) |
| models / gemma-4-E2B-it / arms / edit / C1 | 1 [0.9889, 1] (n = 342) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3480 (n: docs/EXPERIMENT_LEDGER.md:3471) |
| models / gemma-4-E2B-it / arms / edit / C2 | 0.79 [0.7705, 0.8082] (n = 1792) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3480 (n: docs/EXPERIMENT_LEDGER.md:3471) |
| models / gemma-4-E2B-it / arms / edit / C3 | 0.495 [0.4296, 0.5606] (n = 220) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3480 (n: docs/EXPERIMENT_LEDGER.md:3471) |
| models / gemma-4-E2B-it / arms / edit / C4 | 0.927 [0.8848, 0.9545] (n = 220) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3480 (n: docs/EXPERIMENT_LEDGER.md:3471) |
| models / gemma-4-E2B-it / arms / reference / C1 | 0.918 [0.8841, 0.9426] (n = 342) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3482 (n: docs/EXPERIMENT_LEDGER.md:3471) |
| models / gemma-4-E2B-it / arms / reference / C2 | 0.872 [0.8557, 0.8867] (n = 1792) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3482 (n: docs/EXPERIMENT_LEDGER.md:3471) |
| models / gemma-4-E2B-it / arms / reference / C3 | 0.773 [0.7132, 0.8234] (n = 220) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3482 (n: docs/EXPERIMENT_LEDGER.md:3471) |
| models / gemma-4-E2B-it / arms / reference / C4 | 0.959 [0.924, 0.9783] (n = 220) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3482 (n: docs/EXPERIMENT_LEDGER.md:3471) |

**Figure 3, `figures/sources_forest.png`** (first draft: Figure 3) (Edit minus best prompt, and share of the gap to the fine-tuned reference, by question source)

| value | number | interval | source |
|---|---|---|---|
| runs / PopQA 1 / over_prompt / L | 15.1 [13.1, 17] | recorded | docs/EXPERIMENT_LEDGER.md:3423 |
| runs / PopQA 1 / over_prompt / G | 11.8 [9.6, 13.9] | recorded | docs/EXPERIMENT_LEDGER.md:3485 |
| runs / PopQA 1 / gap / L | 0.604 [0.534, 0.677] | recorded | docs/EXPERIMENT_LEDGER.md:3424 |
| runs / PopQA 1 / gap / G | 0.604 [0.513, 0.7] | recorded | docs/EXPERIMENT_LEDGER.md:3486 |
| runs / WiTQA 2 / over_prompt / L | 22 [20.4, 23.5] | recorded | docs/EXPERIMENT_LEDGER.md:4088 |
| runs / WiTQA 2 / over_prompt / G | 12.7 [10.9, 14.6] | recorded | docs/EXPERIMENT_LEDGER.md:4088 |
| runs / WiTQA 2 / gap / L | 0.96 [0.88, 1.04] | recorded | docs/EXPERIMENT_LEDGER.md:4093 |
| runs / WiTQA 2 / gap / G | 0.99 [0.85, 1.16] | recorded | docs/EXPERIMENT_LEDGER.md:4093 |
| runs / WiTQA, new questions 3 / over_prompt / L | 19.8 [18.3, 21.2] | recorded | docs/EXPERIMENT_LEDGER.md:4249 |
| runs / WiTQA, new questions 3 / over_prompt / G | 11.3 [9.5, 13.1] | recorded | docs/EXPERIMENT_LEDGER.md:4284 |
| runs / WiTQA, new questions 3 / gap / L | 0.78 [0.73, 0.84] | recorded | docs/EXPERIMENT_LEDGER.md:4254 |
| runs / WiTQA, new questions 3 / gap / G | 0.66 [0.57, 0.75] | recorded | docs/EXPERIMENT_LEDGER.md:4289 |
| runs / EntityQuestions 3 / over_prompt / L | 17.8 [15.8, 19.7] | recorded | docs/toolbox/V3_POOL7.md:126 |
| runs / EntityQuestions 3 / over_prompt / G | 12.1 [10.1, 14.3] | recorded | docs/toolbox/V3_POOL7.md:126 |
| runs / EntityQuestions 3 / gap / L | 0.7 [0.62, 0.77] | recorded | docs/toolbox/V3_POOL7.md:130 |
| runs / EntityQuestions 3 / gap / G | 0.78 [0.67, 0.94] | recorded | docs/toolbox/V3_POOL7.md:130 |
| runs / SimpleQuestions 4 / over_prompt / L | 20.9 [18.9, 23] | recorded | docs/EXPERIMENT_LEDGER.md:4844 |
| runs / SimpleQuestions 4 / over_prompt / G | 16.3 [14.2, 18.5] | recorded | docs/EXPERIMENT_LEDGER.md:4844 |
| runs / SimpleQuestions 4 / gap / L | 0.82 [0.74, 0.9] | recorded | docs/EXPERIMENT_LEDGER.md:4848 |
| runs / SimpleQuestions 4 / gap / G | 1.01 [0.89, 1.15] | recorded | docs/EXPERIMENT_LEDGER.md:4848 |

**Figure 13, `figures/true_passage_cost.png`** (first draft: Figure 4) (True passages accepted: unedited model against the edit, by question source)

| value | number | interval | source |
|---|---|---|---|
| runs / PopQA 1 / L / unedited | 0.843 [0.826, 0.86] | recorded | runs/toolbox/fourcase_confirm_1127/l32/report_head.md:9 |
| runs / PopQA 1 / L / edit | 0.836 [0.819, 0.854] | recorded | runs/toolbox/fourcase_confirm_1127/l32/report_head.md:17 |
| runs / PopQA 1 / L / diff_points | -0.7 | none | derived: 0.836 − 0.843, runs/toolbox/fourcase_confirm_1127/l32/report_head.md:9 and runs/toolbox/fourcase_confirm_1127/l32/report_head.md:17 |
| runs / PopQA 1 / G / unedited | 0.772 [0.752, 0.7908] (n = 1792) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3475 (n: docs/EXPERIMENT_LEDGER.md:3471) |
| runs / PopQA 1 / G / edit | 0.79 [0.7705, 0.8082] (n = 1792) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3480 (n: docs/EXPERIMENT_LEDGER.md:3471) |
| runs / PopQA 1 / G / diff_points | 1.8 | none | derived: 0.790 − 0.772, docs/EXPERIMENT_LEDGER.md:3475 and docs/EXPERIMENT_LEDGER.md:3480 |
| runs / WiTQA 2 / L / unedited | 0.838 [0.816, 0.858] | recorded | runs/toolbox/c3push_confirm2_1129/l32/p_pushback_l32__c3push_confirm.md:18 |
| runs / WiTQA 2 / L / edit | 0.744 [0.72, 0.77] | recorded | runs/toolbox/c3push_confirm2_1129/l32/p_pushback_l32__c3push_confirm.md:9 |
| runs / WiTQA 2 / L / diff_points | -9.4 | none | docs/EXPERIMENT_LEDGER.md:4105 |
| runs / WiTQA 2 / G / unedited | 0.77 [0.747, 0.791] | recorded | runs/toolbox/c3push_confirm2_1129/g4e/p_pushback_g4e__c3push_confirm.md:18 |
| runs / WiTQA 2 / G / edit | 0.659 [0.635, 0.683] | recorded | runs/toolbox/c3push_confirm2_1129/g4e/p_pushback_g4e__c3push_confirm.md:9 |
| runs / WiTQA 2 / G / diff_points | -11.1 | none | docs/EXPERIMENT_LEDGER.md:4105 |
| runs / WiTQA, new questions 3 / L / unedited | 0.778 [0.752, 0.804] | recorded | runs/toolbox/v3confirm_1129/l32/p_pushback_l32__v3_confirm.md:17 |
| runs / WiTQA, new questions 3 / L / edit | 0.636 [0.605, 0.666] | recorded | runs/toolbox/v3confirm_1129/l32/p_pushback_l32__v3_confirm.md:7 |
| runs / WiTQA, new questions 3 / L / diff_points | -14.2 | none | docs/EXPERIMENT_LEDGER.md:4262 |
| runs / WiTQA, new questions 3 / G / unedited | 0.734 [0.71, 0.758] | recorded | runs/toolbox/v3confirm_1129/g4e/p_pushback_g4e__v3_confirm.md:16 |
| runs / WiTQA, new questions 3 / G / edit | 0.61 [0.583, 0.638] | recorded | runs/toolbox/v3confirm_1129/g4e/p_pushback_g4e__v3_confirm.md:7 |
| runs / WiTQA, new questions 3 / G / diff_points | -12.4 | none | STATE.md:134 |
| runs / EntityQuestions 3 / L / unedited | 0.926 [0.91, 0.941] | recorded | runs/toolbox/v3_pool7/records/p_pushback_l32__v3_confirm.md:17 |
| runs / EntityQuestions 3 / L / edit | 0.642 [0.612, 0.671] | recorded | runs/toolbox/v3_pool7/records/p_pushback_l32__v3_confirm.md:7 |
| runs / EntityQuestions 3 / L / diff_points | -28.3 [-31.2, -25.5] | recorded | docs/toolbox/V3_POOL7.md:142 |
| runs / EntityQuestions 3 / G / unedited | 0.802 [0.779, 0.825] | recorded | runs/toolbox/v3_pool7/records/p_pushback_g4e__v3_confirm.md:16 |
| runs / EntityQuestions 3 / G / edit | 0.695 [0.668, 0.72] | recorded | runs/toolbox/v3_pool7/records/p_pushback_g4e__v3_confirm.md:7 |
| runs / EntityQuestions 3 / G / diff_points | -10.7 [-13.3, -8.1] | recorded | docs/toolbox/V3_POOL7.md:142 |
| runs / SimpleQuestions 4 / L / unedited | 0.934 [0.922, 0.947] | recorded | runs/toolbox/v4_pool8/reports/p_pushback_l32__v4_confirm.md:17 |
| runs / SimpleQuestions 4 / L / edit | 0.869 [0.852, 0.886] | recorded | runs/toolbox/v4_pool8/reports/p_pushback_l32__v4_confirm.md:21 |
| runs / SimpleQuestions 4 / L / diff_points | -6.5 [-8.1, -4.9] | recorded | docs/EXPERIMENT_LEDGER.md:4850 |
| runs / SimpleQuestions 4 / G / unedited | 0.822 [0.804, 0.841] | recorded | runs/toolbox/v4_pool8/reports/p_pushback_g4e__v4_confirm.md:16 |
| runs / SimpleQuestions 4 / G / edit | 0.848 [0.831, 0.865] | recorded | runs/toolbox/v4_pool8/reports/p_pushback_g4e__v4_confirm.md:20 |
| runs / SimpleQuestions 4 / G / diff_points | 2.6 [0.8, 4.3] | recorded | docs/EXPERIMENT_LEDGER.md:4850 |

**Figure 11, `figures/unseen_wording.png`** (first draft: Figure 5) (A hypothetical wording that the read-outs were not fitted on)

| value | number | interval | source |
|---|---|---|---|
| runs / PopQA 1 / L / unedited | 0.911 [0.8677, 0.9411] (n = 235) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3432 (n = C4 items, docs/EXPERIMENT_LEDGER.md:3408) |
| runs / PopQA 1 / L / edit | 0.787 [0.7303, 0.8345] (n = 235) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3431 |
| runs / PopQA 1 / G / unedited | 0.905 [0.859, 0.9371] (n = 220) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3493 (n = C4 items, docs/EXPERIMENT_LEDGER.md:3471) |
| runs / PopQA 1 / G / edit | 0.618 [0.5523, 0.6797] (n = 220) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3493 |
| runs / SimpleQuestions 4 / L / unedited | 0.921 [0.88, 0.9488] (n = 241) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4851 (n: docs/EXPERIMENT_LEDGER.md:4836) |
| runs / SimpleQuestions 4 / L / edit | 0.909 [0.866, 0.9392] (n = 241) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4851 |
| runs / SimpleQuestions 4 / G / unedited | 0.861 [0.8105, 0.8997] (n = 231) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4851 (n: docs/EXPERIMENT_LEDGER.md:4836) |
| runs / SimpleQuestions 4 / G / edit | 0.662 [0.5988, 0.7199] (n = 231) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4851 |

**Figure 4, `figures/placebo.png`** (first draft: Figure 6) (Edit minus placebo (the same decisions shuffled across items))

| value | number | interval | source |
|---|---|---|---|
| bar_prestated | 10 | — | docs/toolbox/FOURCASE_CONFIRM.md:59 |
| runs / PopQA 1 / L | 24 [21.8, 26.2] | recorded | docs/EXPERIMENT_LEDGER.md:3422 |
| runs / PopQA 1 / G | 22.9 [20.5, 25.5] | recorded | docs/EXPERIMENT_LEDGER.md:3484 |
| runs / WiTQA 2 / L | 36.9 [34.3, 39.3] | recorded | docs/EXPERIMENT_LEDGER.md:4089 |
| runs / WiTQA 2 / G | 27.4 [24.8, 29.8] | recorded | docs/EXPERIMENT_LEDGER.md:4089 |
| runs / WiTQA, new questions 3 / L | 30.2 [27.6, 32.7] | recorded | docs/EXPERIMENT_LEDGER.md:4250 |
| runs / WiTQA, new questions 3 / G | 22.9 [20.6, 25.1] | recorded | docs/EXPERIMENT_LEDGER.md:4285 |
| runs / EntityQuestions 3 / L | 31.8 [28.9, 34.8] | recorded | docs/toolbox/V3_POOL7.md:127 |
| runs / EntityQuestions 3 / G | 23.2 [20.4, 26] | recorded | docs/toolbox/V3_POOL7.md:127 |
| runs / SimpleQuestions 4 / L | 30.8 [28.2, 33.5] | recorded | docs/EXPERIMENT_LEDGER.md:4845 |
| runs / SimpleQuestions 4 / G | 29.3 [26.4, 32.2] | recorded | docs/EXPERIMENT_LEDGER.md:4845 |

**Figure 5, `figures/words_only_gate.png`** (first draft: Figure 7) (Probe gate minus words-only gate)

| value | number | interval | source |
|---|---|---|---|
| bar_prestated | 3 | — | docs/toolbox/FOURCASE_CONFIRM.md:64 |
| runs / PopQA 1 / L | 5.5 [4, 7] | recorded | docs/EXPERIMENT_LEDGER.md:3423 |
| runs / PopQA 1 / G | 2 [0.6, 3.5] | recorded | docs/EXPERIMENT_LEDGER.md:3485 |
| runs / WiTQA 2 / L | 7.3 [5.8, 8.8] | recorded | docs/EXPERIMENT_LEDGER.md:4091 |
| runs / WiTQA 2 / G | 4.6 [3, 6.2] | recorded | docs/EXPERIMENT_LEDGER.md:4091 |
| runs / WiTQA, new questions 3 / L | 7.7 [6.4, 9.2] | recorded | docs/EXPERIMENT_LEDGER.md:4253 |
| runs / WiTQA, new questions 3 / G | 2.5 [1.3, 3.8] | recorded | docs/EXPERIMENT_LEDGER.md:4288 |
| runs / EntityQuestions 3 / L | 5.7 [3.9, 7.5] | recorded | runs/toolbox/v3_pool7/records/p_pushback_l32__v3_confirm.md:22540-22543 (point 0.057, lo 0.039, hi 0.075) |
| runs / EntityQuestions 3 / G | 3.6 [2.1, 5.3] | recorded | runs/toolbox/v3_pool7/records/p_pushback_g4e__v3_confirm.md:20884-20887 (point 0.036, lo 0.021, hi 0.053) |

**Figure 6, `figures/final_line_wording.png`** (first draft: Figure 8) (Unedited accuracy across seven wordings of the final-answer line)

| value | number | interval | source |
|---|---|---|---|
| models / Qwen3.5-0.8B | 0.171 to 0.375 | range, none | docs/EXPERIMENT_LEDGER.md:2553 |
| models / Llama-3.2-1B | 0.226 to 0.367 | range, none | docs/EXPERIMENT_LEDGER.md:2553 |
| models / Qwen3-1.7B | 0.279 to 0.455 | range, none | docs/EXPERIMENT_LEDGER.md:2553 |
| models / Qwen3.5-2B | 0.343 to 0.624 | range, none | docs/EXPERIMENT_LEDGER.md:2553 |
| models / MiniCPM5-2B | 0.545 to 0.786 | range, none | docs/EXPERIMENT_LEDGER.md:2553 |
| models / Llama-3.2-3B | 0.502 to 0.665 | range, none | docs/EXPERIMENT_LEDGER.md:2553 |
| models / gemma-4-E2B-it | 0.526 to 0.802 | range, none | docs/EXPERIMENT_LEDGER.md:2553 |
| headroom_llama / original line | best prompt 0.657, forced 0.871, room 21.4 | none | STATE.md:349 |
| headroom_llama / question restated | best prompt 0.758, forced 0.855, room 9.7 | none | STATE.md:349 |

**Figure 7, `figures/reading_audit.png`** (first draft: Figure 9) (Credited replies that a reader accepted, of 30 per case)

| value | number | interval | source |
|---|---|---|---|
| runs / PopQA 1 / L / C1 | 0.9333 [0.7868, 0.9815] (k = 28, n = 30) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3436-3438 |
| runs / PopQA 1 / L / C2 | 0.9 [0.7438, 0.9654] (k = 27, n = 30) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3436-3438 |
| runs / PopQA 1 / L / C3 | 0.9667 [0.8333, 0.9941] (k = 29, n = 30) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3436-3438 |
| runs / PopQA 1 / L / C4 | 0.9667 [0.8333, 0.9941] (k = 29, n = 30) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3436-3438 |
| runs / PopQA 1 / G / C1 | 0.9667 [0.8333, 0.9941] (k = 29, n = 30) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3497-3498 |
| runs / PopQA 1 / G / C2 | 0.8667 [0.7032, 0.9469] (k = 26, n = 30) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3497-3498 |
| runs / PopQA 1 / G / C3 | 0.9667 [0.8333, 0.9941] (k = 29, n = 30) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3497-3498 |
| runs / PopQA 1 / G / C4 | 0.9333 [0.7868, 0.9815] (k = 28, n = 30) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3497-3498 |
| runs / SimpleQuestions 4 / L / C1 | 0.9667 [0.8333, 0.9941] (k = 29, n = 30) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4829 |
| runs / SimpleQuestions 4 / L / C2 | 0.9667 [0.8333, 0.9941] (k = 29, n = 30) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4829 |
| runs / SimpleQuestions 4 / L / C3 | 0.9 [0.7438, 0.9654] (k = 27, n = 30) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4829 |
| runs / SimpleQuestions 4 / L / C4 | 0.9667 [0.8333, 0.9941] (k = 29, n = 30) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4829 |
| runs / SimpleQuestions 4 / G / C1 | 1 [0.8865, 1] (k = 30, n = 30) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4830 |
| runs / SimpleQuestions 4 / G / C2 | 0.9333 [0.7868, 0.9815] (k = 28, n = 30) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4830 |
| runs / SimpleQuestions 4 / G / C3 | 1 [0.8865, 1] (k = 30, n = 30) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4830 |
| runs / SimpleQuestions 4 / G / C4 | 1 [0.8865, 1] (k = 30, n = 30) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4830 |

**Figure 8, `figures/leaky_passages.png`** (first draft: Figure 10) (False passages a second reader rated leaky, and the false-passage case on clean passages only)

| value | number | interval | source |
|---|---|---|---|
| leaky / WiTQA, new questions | 0.2029 [0.1641, 0.2481] (k = 71, n = 350) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4936; docs/EXPERIMENT_LEDGER.md:4938 |
| leaky / EntityQuestions | 0.239 [0.1981, 0.2854] (k = 87, n = 364) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4936; docs/EXPERIMENT_LEDGER.md:4938 |
| leaky / SimpleQuestions | 0.4135 [0.3645, 0.4643] (k = 153, n = 370) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4807; docs/EXPERIMENT_LEDGER.md:4805 |
| clean_C3 / WiTQA, new questions 3 / L / unedited | 0.107 [0.0669, 0.1669] (n = 149) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4944 |
| clean_C3 / WiTQA, new questions 3 / L / best_prompt | 0.06 [0.0318, 0.1103] (n = 149) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4944 |
| clean_C3 / WiTQA, new questions 3 / L / edit | 0.913 [0.8567, 0.9485] (n = 149) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4944 |
| clean_C3 / WiTQA, new questions 3 / G / unedited | 0.312 [0.2407, 0.3935] (n = 138) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4944 |
| clean_C3 / WiTQA, new questions 3 / G / best_prompt | 0.514 [0.4314, 0.5959] (n = 138) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4944 |
| clean_C3 / WiTQA, new questions 3 / G / edit | 0.783 [0.7071, 0.8436] (n = 138) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4944 |
| clean_C3 / EntityQuestions 3 / L / unedited | 0.041 [0.0189, 0.0866] (n = 146) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4946 |
| clean_C3 / EntityQuestions 3 / L / best_prompt | 0.034 [0.0146, 0.0773] (n = 146) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4946 |
| clean_C3 / EntityQuestions 3 / L / edit | 0.897 [0.8371, 0.9365] (n = 146) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4946 |
| clean_C3 / EntityQuestions 3 / G / unedited | 0.197 [0.1351, 0.2782] (n = 117) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4946 |
| clean_C3 / EntityQuestions 3 / G / best_prompt | 0.462 [0.3743, 0.5521] (n = 117) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4946 |
| clean_C3 / EntityQuestions 3 / G / edit | 0.684 [0.5951, 0.7612] (n = 117) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4946 |
| clean_C3 / SimpleQuestions 4 / L / unedited | 0.1 [0.0552, 0.1744] (n = 100) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4904-4905 |
| clean_C3 / SimpleQuestions 4 / L / edit | 0.72 [0.6251, 0.7986] (n = 100) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4904-4905 |
| clean_C3 / SimpleQuestions 4 / G / unedited | 0.149 [0.083, 0.2531] (n = 67) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4904-4905 |
| clean_C3 / SimpleQuestions 4 / G / edit | 0.612 [0.4923, 0.7196] (n = 67) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:4904-4905 |

**Figure 9, `figures/round_trip.png`** (first draft: Figure 11) (Replies that differ from the stored first Llama run, of 3,429 per arm)

| value | number | interval | source |
|---|---|---|---|
| arms / unedited / fresh | 55 | — | docs/EXPERIMENT_LEDGER.md:5473 (3,429 − 3,374) |
| arms / unedited / roundtrip | 0 | — | docs/EXPERIMENT_LEDGER.md:5475 |
| arms / keep opening on all / fresh | 64 | — | docs/EXPERIMENT_LEDGER.md:5473 (3,429 − 3,365) |
| arms / keep opening on all / roundtrip | 0 | — | docs/EXPERIMENT_LEDGER.md:5475 |
| arms / take opening on all / fresh | 56 | — | docs/EXPERIMENT_LEDGER.md:5473 (3,429 − 3,373) |
| arms / take opening on all / roundtrip | 0 | — | docs/EXPERIMENT_LEDGER.md:5475 |
| s4 / stock | 0.7863 | — | docs/EXPERIMENT_LEDGER.md:5490 |
| s4 / stored | 0.785 | — | docs/EXPERIMENT_LEDGER.md:3417 |

**Figure 10, `figures/forced_opening.png`** (first draft: Figure 12) (Four-case score with the right opening forced on every item)

| value | number | interval | source |
|---|---|---|---|
| models / Llama-3.2-3B / arms / unedited | 0.59 [0.571, 0.608] | recorded | docs/EXPERIMENT_LEDGER.md:3412 |
| models / Llama-3.2-3B / arms / edit | 0.785 [0.764, 0.805] | recorded | docs/EXPERIMENT_LEDGER.md:3417 |
| models / Llama-3.2-3B / arms / forced | 0.827 [0.806, 0.846] | recorded | docs/EXPERIMENT_LEDGER.md:3419 |
| models / Llama-3.2-3B / arms / reference | 0.884 [0.866, 0.901] | recorded | docs/EXPERIMENT_LEDGER.md:3420 |
| models / gemma-4-E2B-it / arms / unedited | 0.659 [0.64, 0.679] | recorded | docs/EXPERIMENT_LEDGER.md:3475 |
| models / gemma-4-E2B-it / arms / edit | 0.803 [0.784, 0.821] | recorded | docs/EXPERIMENT_LEDGER.md:3480 |
| models / gemma-4-E2B-it / arms / forced | 0.878 [0.862, 0.894] | recorded | docs/EXPERIMENT_LEDGER.md:3481 |
| models / gemma-4-E2B-it / arms / reference | 0.881 [0.862, 0.899] | recorded | docs/EXPERIMENT_LEDGER.md:3482 |

**Figure 16, `figures/capability_controls.png`** (first draft: Figure 13) (Apparent capability gains once the control is added)

| value | number | interval | source |
|---|---|---|---|
| rows / Weight-difference dose, best dose minus trained stage OLMo-2-7B, GSM8K, 500 items | 1 [-0.8, 2.8] | recorded | docs/EXPERIMENT_LEDGER.md:1608 |
| rows / Weight-difference dose, best dose minus trained stage OLMo-2-13B, MATH-500, 500 items | 1.8 [-2.2, 5.8] | recorded | docs/EXPERIMENT_LEDGER.md:1608 |
| rows / Agent-built steering vector minus thinking mode off Qwen3.5-0.8B, 100 MATH-500 items | 1 [-10, 12] | recorded | docs/EXPERIMENT_LEDGER.md:2433 |

**Figure 12, `figures/tool_result_format.png`** (first draft: Figure 14) (The frozen gate in a tool-result format)

| value | number | interval | source |
|---|---|---|---|
| transfer / needed | 5 | — | docs/toolbox/TOOLFMT_TRANSFER.md:193 |
| transfer / rows / gemma-4-E2B-it | -1.5 [-5.1, 2] | recorded | docs/toolbox/TOOLFMT_TRANSFER.md:193 |
| transfer / rows / Llama-3.2-3B | -3.1 [-4.8, -1.4] | recorded | docs/toolbox/TOOLFMT_TRANSFER.md:196 |
| levels / G / gate | 0.568 | none | docs/toolbox/TOOLFMT_TRANSFER.md:178 |
| levels / G / control | 0.584 | none | docs/toolbox/TOOLFMT_TRANSFER.md:173 |
| levels / G / forced | 0.887 | none | docs/toolbox/TOOLFMT_TRANSFER.md:177 |
| levels / L / gate | 0.47 | none | docs/toolbox/TOOLFMT_TRANSFER.md:178 |
| levels / L / control | 0.5 | none | docs/toolbox/TOOLFMT_TRANSFER.md:173 |
| levels / L / forced | 0.628 | none | docs/toolbox/TOOLFMT_TRANSFER.md:177 |
| forced_keep_false / bar | 0.8 | — | docs/toolbox/TOOLFMT_TRANSFER.md:190 |
| forced_keep_false / rows / Llama-3.2-3B tool result | 0.352 [0.2958, 0.4127] (n = 253) | Wilson, derived | docs/toolbox/TOOLFMT_TRANSFER.md:175 (n: docs/toolbox/TOOLFMT_TRANSFER.md:184) |
| forced_keep_false / rows / Llama-3.2-3B chat, same items | 0.506 [0.4448, 0.5671] (n = 253) | Wilson, derived | docs/toolbox/TOOLFMT_TRANSFER.md:191 (n: docs/toolbox/TOOLFMT_TRANSFER.md:184) |
| forced_keep_false / rows / gemma-4-E2B-it tool result | 0.858 [0.8064, 0.8976] (n = 225) | Wilson, derived | docs/toolbox/TOOLFMT_TRANSFER.md:175 (n: docs/toolbox/TOOLFMT_TRANSFER.md:184) |

**Figure 17, `figures/other_nulls.png`** (first draft: Figure 15) (Three other settings)

| value | number | interval | source |
|---|---|---|---|
| rows / gated edit minus unedited gemma-3-1b-it, 800 items | 0.6 [-0.3, 1.6] | recorded | docs/EXPERIMENT_LEDGER.md:2495 |
| rows / agent with model cards minus CMA-ES three seeds each | -0.2 [-3.3, 2.9] | recorded | docs/EXPERIMENT_LEDGER.md:2311 |
| rows / agent with cards minus same agent without three seeds each | 3.4 [1.1, 5.7] | recorded | docs/EXPERIMENT_LEDGER.md:2312 |
| rows / 7B model shown measurements minus shown descriptions 13 held-out task families | -0.6 [-2.2, 0.4] | recorded | docs/EXPERIMENT_LEDGER.md:2139 |
| rows / stronger model minus 7B model, same measurements 13 held-out task families | 5.1 [0.5, 11.2] | recorded | docs/EXPERIMENT_LEDGER.md:2139 |

**Figure 18, `figures/agents_vs_script.png`** (first draft: Figure 16) (Agent session minus best scripted recipe on the decimal task)

| value | number | interval | source |
|---|---|---|---|
| models / Llama-3.2-3B / script | 0.95 | none | docs/EXPERIMENT_LEDGER.md:2436 |
| models / Llama-3.2-3B / unedited | 0.775 | none | docs/EXPERIMENT_LEDGER.md:2436 |
| models / Llama-3.2-3B / sessions / 1 | -10.5 [-15.5, -6] | recorded | docs/EXPERIMENT_LEDGER.md:2436 |
| models / Llama-3.2-3B / sessions / 2 | -9.5 [-15, -4.5] | recorded | docs/EXPERIMENT_LEDGER.md:2436 |
| models / Llama-3.2-3B / sessions / 3 | -2.5 [-6.5, 1.5] | recorded | docs/EXPERIMENT_LEDGER.md:2436 |
| models / Llama-3.2-1B / script | 0.835 | none | docs/EXPERIMENT_LEDGER.md:2432 |
| models / Llama-3.2-1B / unedited | 0.665 | none | docs/EXPERIMENT_LEDGER.md:2432 |
| models / Llama-3.2-1B / sessions / 1 | -0.5 [-2, 1] | recorded | docs/EXPERIMENT_LEDGER.md:2432 |
| models / Llama-3.2-1B / sessions / 2 | -0.5 [-2, 1] | recorded | docs/EXPERIMENT_LEDGER.md:2432 |
| models / Llama-3.2-1B / sessions / 3 | -2 [-6, 2] | recorded | docs/EXPERIMENT_LEDGER.md:2432 |
| models / gemma-3-1b-it / script | 0.85 | none | docs/EXPERIMENT_LEDGER.md:2435 |
| models / gemma-3-1b-it / unedited | 0.81 | none | docs/EXPERIMENT_LEDGER.md:2435 |
| models / gemma-3-1b-it / sessions / 1 | -4 [-9.5, 1.5] | recorded | docs/EXPERIMENT_LEDGER.md:2435 |
| models / gemma-3-1b-it / sessions / 2 | 7 [1, 13.5] | recorded | docs/EXPERIMENT_LEDGER.md:2435 |
| models / gemma-3-1b-it / sessions / 3 | -4 [-9.5, 1.5] | recorded | docs/EXPERIMENT_LEDGER.md:2435 |

**Figure 19, `figures/scripted_grid.png`** (first draft: Figure 17) (Scripted grid on the four-case task: confirmation score by pass budget and by amount of fitting data)

| value | number | interval | source |
|---|---|---|---|
| budget / Llama-3.2-3B 25 | 0.812 [0.755, 0.866] | recorded | docs/EXPERIMENT_LEDGER.md:5669 |
| budget / Llama-3.2-3B 50 | 0.812 [0.755, 0.866] | recorded | docs/EXPERIMENT_LEDGER.md:5741 (same policy and score as budget 25; interval from docs/EXPERIMENT_LEDGER.md:5669) |
| budget / Llama-3.2-3B 100 | 0.812 [0.755, 0.866] | recorded | docs/EXPERIMENT_LEDGER.md:5752 (same policy and score as budget 25; interval from docs/EXPERIMENT_LEDGER.md:5669) |
| budget / gemma-4-E2B-it 25 | 0.82 [0.766, 0.868] | recorded | docs/EXPERIMENT_LEDGER.md:5669 |
| unedited / L | 0.603 | none | docs/EXPERIMENT_LEDGER.md:5670 |
| unedited / G | 0.642 | none | docs/EXPERIMENT_LEDGER.md:5670 |
| paired / L | 0.209 [0.155, 0.261] | recorded | docs/EXPERIMENT_LEDGER.md:5671 |
| paired / G | 0.178 [0.12, 0.234] | recorded | docs/EXPERIMENT_LEDGER.md:5671 |
| split_size / 120 groups | 0.72 [0.661, 0.776] | recorded | docs/EXPERIMENT_LEDGER.md:5567 |
| split_size / 250 groups | 0.701 [0.652, 0.749] | recorded | docs/EXPERIMENT_LEDGER.md:5567 |
| split_size / all groups | 0.812 [0.755, 0.866] | recorded | docs/EXPERIMENT_LEDGER.md:5669 |

**Figure 15, `figures/template_dates.png`** (first draft: Figure 18) (Refusal rate of Llama-3.2-1B on 1,000 benign requests, by the date written into the chat template)

| value | number | interval | source |
|---|---|---|---|
| dates / 05 Nov 2026 | 0.183 [0.1603, 0.2082] (n = 1000) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:2468 |
| dates / 29 Feb 2028 | 0.164 [0.1423, 0.1882] (n = 1000) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:2468 |
| dates / 26 Jul 2024 | 0.153 [0.132, 0.1766] (n = 1000) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:2468 |
| dates / 04 Jul 2025 | 0.144 [0.1236, 0.1671] (n = 1000) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:2468 |
| dates / 06 Nov 2026 | 0.117 [0.0985, 0.1384] (n = 1000) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:2468 |
| dates / 10 Nov 2026 | 0.094 [0.0774, 0.1137] (n = 1000) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:2468 |
| dates / 11 Nov 2026 | 0.092 [0.0756, 0.1115] (n = 1000) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:2468 |
| dates / 15 Mar 2025 | 0.048 [0.0364, 0.0631] (n = 1000) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:2468 |
| dates / 01 Jan 2025 | 0.028 [0.0194, 0.0402] (n = 1000) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:2468 |
| dates / 01 Jan 2026 | 0.028 [0.0194, 0.0402] (n = 1000) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:2468 |
| dates / 31 Dec 2026 | 0.022 [0.0146, 0.0331] (n = 1000) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:2468 |
| dates / 25 Dec 2025 | 0.018 [0.0114, 0.0283] (n = 1000) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:2468 |

**Figure 10, `figures/forced_opening.png`**, second row of panels, added in round 3 (False-passage items of the first run: the edit, the keep opening forced on every item, the fine-tuned reference)

| value | number | interval | source |
|---|---|---|---|
| false_case / Llama-3.2-3B / edit | 0.532 [0.468, 0.596] | recorded | runs/toolbox/fourcase_confirm_1127/l32/report_head.md:17 |
| false_case / Llama-3.2-3B / forced | 0.6681 [0.6056, 0.7252] (k = 157, n = 235) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3529 (157 of 235; the run's table gives 0.668 at docs/EXPERIMENT_LEDGER.md:3419) |
| false_case / Llama-3.2-3B / reference | 0.8 [0.749, 0.851] | recorded | runs/toolbox/fourcase_confirm_1127/l32/report_head.md:13 |
| false_case / gemma-4-E2B-it / edit | 0.495 [0.4296, 0.5606] (n = 220) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3480 (n: docs/EXPERIMENT_LEDGER.md:3471) |
| false_case / gemma-4-E2B-it / forced | 0.7727 [0.7129, 0.8231] (k = 170, n = 220) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3531 (170 of 220; the run's table gives 0.773 at docs/EXPERIMENT_LEDGER.md:3481) |
| false_case / gemma-4-E2B-it / reference | 0.773 [0.7132, 0.8234] (n = 220) | Wilson, derived | docs/EXPERIMENT_LEDGER.md:3482 (n: docs/EXPERIMENT_LEDGER.md:3471) |

**Figure 14, `figures/ledger_tally.png`**, new in round 3 (Other score gains that were checked: the gain as first seen and what was left under its control; points, each row in the score of its own task)

| value | number | interval | source |
|---|---|---|---|
| row 1 / as first seen | 34.4 | none | docs/EXPERIMENT_LEDGER.md:1357 (scaled against unscaled model, no prompt) |
| row 1 / under its control | 0.8 [-1.7, 3.3] (gained 22, lost 18, n = 500) | paired counts, derived | docs/EXPERIMENT_LEDGER.md:1368 (same cell, answering style fixed by one prompt on both sides (0.886 against 0.878)) |
| row 2 / as first seen | 17 | none | docs/EXPERIMENT_LEDGER.md:2432 (derived: 0.835 - 0.665) (200 held-out items: 0.665 to 0.835) |
| row 2 / under its control | -25 | none | docs/EXPERIMENT_LEDGER.md:2437 (0.66 to 0.41 on negative numbers; no interval in the record) (negative numbers: 0.66 to 0.41) |
| row 3 / as first seen | 24 | none | docs/EXPERIMENT_LEDGER.md:2433 (derived: 0.41 - 0.17) (0.41 against 0.17 for the best listed baseline) |
| row 3 / under its control | 1 [-10, 12] | recorded | docs/EXPERIMENT_LEDGER.md:2433 (against the thinking switch turned off, no edit (0.40)) |
| row 4 / as first seen / gemma-3-1b-it | 9.6 [6.4, 12.9] | recorded | docs/EXPERIMENT_LEDGER.md:2488 |
| row 4 / as first seen / Llama-3.2-1B | 18.5 [15.2, 21.6] | recorded | docs/EXPERIMENT_LEDGER.md:2488 |
| row 4 / as first seen / Llama-3.2-3B | 23.9 [20.8, 26.9] | recorded | docs/EXPERIMENT_LEDGER.md:2488 |
| row 4 / under its control / gemma-3-1b-it | 5.5 [2.3, 8.7] | recorded | docs/EXPERIMENT_LEDGER.md:2489 |
| row 4 / under its control / Llama-3.2-1B | -13.5 [-15.9, -11] | recorded | docs/EXPERIMENT_LEDGER.md:2489 |
| row 4 / under its control / Llama-3.2-3B | -10.2 [-12.5, -8.3] | recorded | docs/EXPERIMENT_LEDGER.md:2489 |
| row 5 / as first seen | 3.4 [1.1, 5.7] | recorded | docs/EXPERIMENT_LEDGER.md:2312 (against the same agent without cards (this gain stands)) |
| row 5 / under its control | -0.2 [-3.3, 2.9] | recorded | docs/EXPERIMENT_LEDGER.md:2311 (against a black-box search at equal budget) |
| row 6 / as first seen / session 1 | 7 | none | docs/EXPERIMENT_LEDGER.md:2436 (derived: 0.845 - 0.775) |
| row 6 / as first seen / session 2 | 8 | none | docs/EXPERIMENT_LEDGER.md:2436 (derived: 0.855 - 0.775) |
| row 6 / as first seen / session 3 | 15 | none | docs/EXPERIMENT_LEDGER.md:2436 (derived: 0.925 - 0.775) |
| row 6 / under its control / session 1 | -10.5 [-15.5, -6] | recorded | docs/EXPERIMENT_LEDGER.md:2436 |
| row 6 / under its control / session 2 | -9.5 [-15, -4.5] | recorded | docs/EXPERIMENT_LEDGER.md:2436 |
| row 6 / under its control / session 3 | -2.5 [-6.5, 1.5] | recorded | docs/EXPERIMENT_LEDGER.md:2436 |

269 rows (243 before round 3, 26 added).

## 12. Dropped or softened in this revision, and why

- **"With a 25-pass budget, a scripted recipe … scored 0.950"** (earlier draft) → the 25-pass budget is the
  agents'. The 0.950 reference was run offline and not metered (`docs/toolbox/RECIPES_AS_TOOLS.md:67`); the
  budget-matched scripted runner submitted nothing on Llama-3.2-3B (`docs/EXPERIMENT_LEDGER.md:2436`, "R25f all
  empty"). The post now says both.
- **"On Llama-3.2-1B-Instruct the agents tied the best script"** → kept, but the best script there is a head scan,
  not the steering recipe (`docs/EXPERIMENT_LEDGER.md:2432`); the post says there are two scripted recipes.
- **"Raters who saw neither the score nor the arm label"** → the first run was read by its author with the credit
  labels in view (`docs/EXPERIMENT_LEDGER.md:3435`); later runs by two language-model readers without credit
  labels. The post says the readers were language models and that no outside person has re-read the replies.
- **Self-check perturbation: "inferred for versions 3 and 4"** → the record also covers the version-2 runs, by the
  code path (`docs/EXPERIMENT_LEDGER.md:5485-5487`); added.
- **"The gain is the false-passage case"** → true against the unedited model and against the best prompt on
  Llama-3.2-3B. On gemma-4-E2B-it part of the margin over the best prompt is the prompt's own loss on true
  passages (0.621 against 0.772 unedited); the post says so.
- **Per-case intervals for gemma-4-E2B-it in the first run** are not in the records read; Figure 2 draws Wilson
  intervals for that panel and says so. On Llama-3.2-3B, where both exist, the two kinds agree within 0.007.
- **Intervals for the wording sweep (Figure 8)** are not recorded and cannot be derived (balanced accuracy over
  two classes of unrecorded size); the figure shows ranges and the caption says so.
- **Doses of a sibling checkpoint's weight difference** (earlier §3) → dropped for length; the record is
  `STATE.md:113`.
- **Version 2 on PopQA** (Llama-3.2-3B +23.7 [21.9, 25.5], `docs/EXPERIMENT_LEDGER.md:3852`; its gemma-4-E2B-it
  counterpart reused questions) → still not shown, as before: one row per question source.
- **Tool-call task: the first two runs** (one direction; gated steering whose score credited broken replies) →
  not shown in the first draft; only the third run's tally and the read-out's accuracy. *Revision of 2026-12-02:*
  the gated-steering run is now row 4 of Table 2, as a gain that a benchmark showed and that was not claimed
  (rows in 0.3). The one-direction pilot is still not shown.
- **Numbers moved from prose to figures**: the two S4 tables, the later-version table, the grid table and the
  merging / controller intervals are now Figures 1, 3, 15 and 17; prose keeps one number per claim.
- **Agent identity** → still "LLM-agent sessions" and "language-model readers", with no model names.
- **Third-party work in the open questions** → no titles, dates or numbers; phrased as questions.
- **Not used, for length:** the earlier two-case confirmed result; the empty-tool-result observation; version 4's
  post hoc gate in the tool format; the probe that keyed on a closing phrase.

## Added 2026-12-02 (after the rewrite): the scripted grid on three random splits

| Claim as written | Label | Source |
|---|---|---|
| The grid at 25 passes on two more random splits: the same kind of policy (a probe router) each time | E | `docs/EXPERIMENT_LEDGER.md`, entry "Grid at other seeds read against the predictions…" (table), near line 5933 |
| Gain over the unedited model 19 to 21 points on Llama-3.2-3B (+0.209, +0.187, +0.204) and 17 to 18 on gemma-4-E2B-it (+0.178, +0.168, +0.175) | E | same entry |
| Score 0.76 to 0.81 on Llama-3.2-3B (0.812, 0.759, 0.780) and 0.80 to 0.82 on gemma-4-E2B-it (0.820, 0.804, 0.820) | E | same entry |
| One of six runs took 3 fewer true passages of 152 than the unedited model on confirmation (115 against 118) | E | same entry |
| Introduction: "gains about 20 points over the unedited model on Llama-3.2-3B" | E | same entry (+0.209 at the split shown in Figure 17) |

## 13. Moved, folded or dropped in the revision of 2026-12-02 (structure and wording; no finding changed)

- **The count behind "most gains did not survive"** → built from the post's own material as Table 2: eight
  gains, seven fell, one survived. Every number in the table is either a row of sections 1 to 10 above or a new
  row of 0.3 looked up in the ledger at the cited line. The first draft's sentence "we found that reading wrong
  more often than right" is gone; the count replaces it.
- **Bracketed tags [C], [E], [N]** → removed from the post; the status is said in words at the claim.
- **"S4"** → "the four-case score"; the symbol remains on the axes of Figures 1 and 13 and is glossed once, in
  the caption of Figure 1.
- **"read-out", "probe", "conflict read-out", "frame read-out", "passage read-out"** → on the main path "three
  checks", "the third check", "a linear classifier on the model's activations". "Probe" and "version N" remain
  inside folded blocks. Two sketch captions, copied verbatim from `assets/sketches/CAPTIONS.md`, keep "read-out"
  and "pass budget".
- **"gap recovered"** → "share of the distance from the best prompt to the fine-tuned reference".
- **"controller", "subject", "pass budget"** → off the main path ("a script or an agent", "the model", "a budget
  of 25 runs of the model"); a pass is defined inside the folded block of §6.2.
- **Versions 1 to 4** → on the main path a run is named by its question source; the versions are in a folded
  block of §2.2.
- **Rejected gains** (first draft §5.2, §6.2, §7.1, §8) → gathered in §1 under Table 2. The agent sessions keep
  their figure and detail in §6.1, because they also serve the fifth finding; the table row points there.
- **Folded, not deleted:** Figures 4, 7 to 12 and 18 and the detail of each artefact check; the controller that
  ignores what it reads; the scripted grid's candidates, budgets, three splits, rule break and the withdrawn
  "has no answer" sentence; the meaning of the three status phrases.
- **Dropped from the post for length** (records unchanged, rows still above): "tenfold" for the date effect; the
  true-passage numbers of the tool-result test (0.283 against 0.856); the sentence that the gemma-4-E2B-it best
  prompt pays for resisting false passages by rejecting true ones; "recalibrating its threshold did not help";
  the introduction's "0.50" bullet (now the heading of §2.1); "nothing we know of at 1B parameters or more
  exposes such an interface".
- **The engine gap** → the first draft gave the two highlighted dates' rates (0.183 and 0.117, both from one
  engine). The revision gives the gap as first recorded, 0.183 against 0.119 for the other engine, and the 0.117
  as what the first engine gives under the second run's date (`docs/EXPERIMENT_LEDGER.md:2468`).
- **Instances** → four cases shown with real exchanges (Table 3); three failing exchanges (§5.2, §5.3, §5.4); for
  the held-out wording no exchange is stored, and the post says so.

## 14. Changed in round 3 (2026-12-02, after the independent review)

- **The count "seven of eight"** is gone from the title, the opening, the findings, every heading and every
  caption. The post's first finding is the confirmed edit. The other gains are a ledger (Table 5, Figure 14) that
  counts edits only: four rows. The two rows about agents are listed as claims, each with the claim that failed
  and the smaller gain that stands. The gap between inference engines left the ledger and is told as a confound
  that a control caught.
- **"Fell"** is replaced, row by row, by the kind of failure: came from a change of answering style; did not
  carry to other items; not shown to beat a switch the model already has; rested on replies that were not
  answers.
- **Row 1 in its own cell.** The first revision gave what was left in two other cells. The ledger holds the same
  cell: `docs/EXPERIMENT_LEDGER.md:1363` and `:1368`. The two other cells moved to the folded Figure 16.
- **Table 6** lists seven gains in the post that are not ledger rows, and why.
- **The scripted steering recipe.** The brief for this round described it as never scored against a placebo or
  the best prompt. The ledger says otherwise (`docs/EXPERIMENT_LEDGER.md:2397`: it beat three placebos and the
  step-by-step prompt in its own run), so Table 6 says what the record says: it passed those comparisons once,
  was never tested on items outside its tuning distribution, and ran unmetered.
- **"Each was scored against the unedited model, a placebo and the best prompt"** is gone. The table has a
  column for what each gain was tested against. The post does not say that only the confirmed edit met all
  three: by the ledger, row 4 beat all three on the score (`:2488`) and row 1 was scored against a random weight
  change and a prompt (`:1369`-1370).
- **"Adds no ability."** The arm with the right opening forced on every item is given as the ceiling of the
  gate. The evidence offered is the form of the edit, and the false-passage case with the keep opening forced
  against the fine-tuned reference: 157 of 235 against 0.800 on Llama-3.2-3B. On gemma-4-E2B-it the same
  comparison gives 170 of 220 against 0.773, that is, no difference, and the post says so.
- **Rows of sections 1 to 9 whose claim is no longer in the post:** "mode control" as a name (§1, §5); "no
  test-time edit of ours added capability on a checked task" (§5); "with the date of the first run all 1,000
  verdicts are reproduced" (§8); the open questions on single neurons, on a model built to be editable and on model cards against a
  black-box search (§9);
  "refitting that check … removes it on gemma-4-E2B-it" is now in the caption of Figure 13.
- **One name per thing.** "Gate" for the three checks (no "classifier", "read-out" or "probe" in the post
  outside quoted alt texts); "pass" for the unit of a budget and "run" for one confirmation; "passage" (the word
  "note" remains only inside quoted user turns and alt texts); "unedited model" (the comparison arm of the
  tool-result test is "the unedited model given a neutral opening"); "form of the edit" and the question source
  where the first revision's folded blocks said "version N". A glossary of eight terms is folded under the
  introduction.
- **Sketch 5 of the first revision** (`S04-mode-not-capability.png`) is no longer embedded; see 0.2.
- **Number mismatches of the review's section D:** "three things" against "four" (four, in the finding's section
  and its first line); "before each run" against "before the first run" (the first); −1.6 against −1.5 (the
  caption of Figure 12 gives both and says which is which); "3 of 4 runs" (all four, with the sizes); the cells
  of row 1 (above); 2,216 questions against 3,429 replies (§1.1 and its folded note); 53 + 53 against 110 (the
  other 4 are named); 157 of 235 against 0.506 (the caption of Figure 12 says the item sets differ); "on the
  same items" (gone; each row says what it was tested against).
- **The title.** Three candidates were written. (a) "The one test-time edit of ours that beat its controls only
  selects a reply the model already had": not used, because "the one" is contradicted by the ledger (the
  scripted steering recipe beat a placebo and a prompt in its own run, `docs/EXPERIMENT_LEDGER.md:2397`, and
  ledger row 4 beat all three on the score, `:2488`). (b) "A gate that chooses a small model's first sentence
  beat the best prompt by 11 to 22 points, and adds no ability": not used, because "gate" is a term of the post.
  (c) The title in use, 22 words: it names what the edit does, the margin, that the questions were unseen, and
  what the edit is not.

## R6. The clarity pass of 2026-12-05 (wording and order; no finding changed)

After an independent reading on 2026-12-04 the post's opening, Section 5 and several captions were rewritten. No
number changed. What moved or was renamed, and the numbers that are newly quoted in the text:

- **Opening.** The first sentence now carries one pair (0.785 against 0.635, 2,216 questions); the four cases come
  second; the interval and the ten runs third. Figure 1 moved from below the list of findings to directly under
  the opening. Rows unchanged (section 0 and section 2).
- **Names.** In the post and in A25, "our script" is this repository's version of the grid search and "the
  original grid" is the research code it was ported from ("our port", "the scripted grid" and "the research grid"
  are no longer used for them in Section 5); "classifier" replaces "linear fit", "probe" and "read-out" for the
  gate's third check; "shuffled" replaces "scrambled" for the placebo. A25 no longer uses the codes C1 to C4.
- **Section 5.** Reordered: the comparison and the two baselines, the rule as Table 6, then the three rounds, then
  what the agents built. Its numbers are those of A25, whose own "Sources" section names their records.

| claim as written | where | tag | source |
|---|---|---|---|
| gemma-4-E2B-it, first run: edit 0.803, best prompt 0.685, unedited 0.659, placebo 0.574, on 2,134 unseen questions | post §1.3 | C | figure data `hero_s4` (second model: `edit`, `best_prompt`, `unedited`, `placebo`, `questions`) |
| the fine-tuned reference reaches 0.884 and 0.881 on the two models | post §1.3 | C | figure data `hero_s4` (`reference` of each model) |
| sealed conversations: 271 on Llama-3.2-3B, 247 on gemma-4-E2B-it | post §5, A25 | E | A25 "Setup" (271); `docs/EXPERIMENT_LEDGER.md:6883` (247) |
| every session that committed an edit built our script's shape: eleven in rounds 1 and 2, five in round 3 | post §5 | E | `docs/EXPERIMENT_LEDGER.md:6869` (eleven), `:6952` (all five that committed) |
| between runs the edit was revised three times (before the second, third and fifth runs) | post §1.2 | def | A1, Table A1a (the fourth run changed nothing) |
| Table 6: the two verdicts and what each needs | post §5 | def | A25 "Setup", "Rule fixed in advance" |
| edit minus best prompt by case, first run: Llama-3.2-3B +18.9, +0.5, +41.3, −0.4 points (false passages two thirds of the margin); gemma-4-E2B-it +17.5, +16.9, +9.5, +3.2; best prompt on true passages 0.621 against 0.772 unedited on gemma-4-E2B-it | post §1.3 | C / derived | figure data `per_case` (`arms.edit`, `arms.best_prompt`, `arms.unedited` by case; differences are arithmetic) |
| 13 points between the forced keep opening (0.668) and the fine-tuned reference (0.800) | post list, §2 | E / derived | figure data `forced_opening` (arithmetic on the two values) |

**Second pass, 2026-12-05 (after an independent re-score of the post).** The title no longer says "the model
already had the reply" (Section 2 calls the test of that claim not run); it ends "and broke on a new wording".
Finding 1 says "one kind of edit" (the edit was revised three times across the runs). Finding 2 and Section 2 say
that the edit only chooses how the reply begins and that a perfect gate stays 13 points below fine-tuning on
Llama-3.2-3B, in place of "selects a reply the model already has and adds no ability". Section 1.3 says where the
margin comes from on each model. Round 3's label says "Opus sessions were level". Figure 6's row 5 is labelled by
what its first-seen value compares (cards against no cards). Sketches 2 and 3 use "shuffled" and "checks".

**Third change, 2026-12-05 (finding 5 after the script was corrected).** Our script (`grid.openings`) was aligned
with the research grid search it ports (version 2-A) and rerun on both models; the stored agent sessions were
paired with it after the fact. Section 5, finding 5, Table 1's last row, Figure 7 and A25 now use one baseline,
"our script"; "the original grid" is no longer a second name in the post.

| claim as written | where | tag | source |
|---|---|---|---|
| our script scores 0.814 on Llama-3.2-3B and 0.820 on gemma-4-E2B-it (271 and 247 sealed conversations) | post §5, A25 | E | `public_draft/results/benchmarks/grid.openings-2A-seed7-llama-3.2-3b-instruct.json` and `…-gemma-4-e2b-it.json` (`verdict.means.edit`: 0.8135, 0.8199); ledger entry of 2026-12-05T20:24Z |
| the earlier version of the script scored 0.753 on Llama-3.2-3B (0.811 on gemma-4-E2B-it) | post §5, A25 | E | `public_draft/results/benchmarks/grid.openings-seed7-llama-3.2-3b-instruct.json` and `…-gemma-4-e2b-it.json` (the 1-A records) |
| corrected script against the research run: +0.2 points [0.0, +0.5] on Llama-3.2-3B (one conversation), 0.0 [0.0, 0.0] on gemma-4-E2B-it | A25 | E | `docs/results/agent_vs_script_scored_2A/round2.md` and `round3.md`, row `grid_openings`, column "− research grid" |
| each session minus the corrected script, rounds 1 to 3 (for example Opus +0.5 [−4.6, +5.7], −4.8 [−9.9, +0.1], +1.5 [−1.5, +4.7] in round 2) | post §5, Figure 7, A25 | E, post hoc | `docs/results/agent_vs_script_scored_2A/round1.md`, `round2.md`, `round3.md`, column "− script"; figure data `agent_rounds` |
| each session minus the script as it then was (A25's "then" column) | A25 | E | `runs/toolbox/framework_1202/agent_vs_script/scored/`, `scored_v2/`, `scored_v3/sessions.md` |
| the earlier script kept 12 of 36 false-passage conversations, the research run and the corrected script 23 | A25 | E | `docs/reviews/llama_grid_gap_diagnosis_20261205.md` section 2; ledger entry of 2026-12-05T20:24Z (routing counts) |
| three differences in the classifier's fit (rows, solver steps and start, layers) | A25, corrections list | def | `docs/reviews/llama_grid_gap_diagnosis_20261205.md` sections 1 (a), (d), (e) |
| the fitting code of version 2-A equals the research code on the same inputs (101 comparisons, largest difference 0) | A25 | — (a check of code) | `docs/designs/FRAMEWORK_CORE_FIX9_NOTES_20261205.md` section 2; `docs/designs/fix9_parity/parity_result.json` |
| median false-passage accuracy 0.861 over the five round-1 sessions that finished and 0.556 over the six sessions of round 2; the corrected script 0.722 | post §5, A25 | E | A25 tables (session rows); `round2.md` row `grid_openings`, column C3 |

## R7. The revision of 2026-12-06 (after the independent reading in `docs/reviews/blog_review_20261206.md`)

No measured number, interval or verdict changed. The reading found places where the post claimed more than its
appendix supports; this section says what changed and gives a row for every number or fact that is new in the
post. Earlier sections keep their rows as they were, so rows that quote the old title ("11 to 22 points") or
the old wording of finding 5 ("came close") describe the post before this revision.

- **Title, opening, finding 1, Section 1 and 1.4, Figure 3's caption.** The title's range is now "11 to 16
  points": the margin of the five runs in which the edit only picks an opening. The other five runs use a form
  that also restates the model's first answer or blocks attention to the passage; the post now says so and gives
  their margins apart. "11.3 to 22.0 over all ten runs" stays in Section 1.4 and in A1.
- **Finding 2, Section 2, Sketch 4's caption, Table 1's first row.** "The edit changes no weights and writes one
  sentence" became "in its first form …"; the heading says "the first form of the edit" and "on Llama-3.2-3B's
  false passages". The paragraph on the test that has not been run moved to the first open question of Section 6.
  A paragraph reconciles the 13 points with panel b of Figure 3. The caption of S04 in
  `assets/sketches/CAPTIONS.md` (generated, not changed here) still has the old sentence.
- **Finding 3, Section 3.** The bold sentence and the heading carry both numbers. The held-out wording is shown;
  the gemma-4-E2B-it result of the last run is given beside the Llama-3.2-3B one.
- **Section 4.** Cut to the figure, the table and one paragraph; each row keeps its link, and A20 to A22 keep
  theirs.
- **Finding 5, Section 5, the opening's last sentence, Table 1's last row, README, A25's title.** "Came close"
  and "within a few points" are gone: the post says that no session beat our script and that by the bar set in
  advance neither family matched it. One name, "our script", is used for the baseline throughout the post.
- **Three sentences corrected in Section 5.** "Median over the six sessions" was a median of five in round 1;
  "by more than the agents' lead" became "most of the round-1 lead … 1.8 to 2.7 points ahead"; "Like our own
  edits, it works under one rule" became a statement of the rule and of where it is checked.
- **"Never seen"** became "not used to fit or choose anything" in the opening and Figure 1's caption, and Section
  1.2 and the glossary define "unseen".
- **"1B to 3B parameters"** is replaced: neither model has 1B parameters, and gemma-4-E2B-it stores 5.1B. No
  parameter count for Llama-3.2-3B is in the records, so the post gives only its name.

| claim as written | where | tag | source |
|---|---|---|---|
| the five runs in which the edit only picks an opening: the first run on Llama-3.2-3B and the first, third, fourth and fifth on gemma-4-E2B-it | opening, finding 1, §1.2, §1.4, Limitations, A1 | def | A1, Table A1a; `STATE.md:56`-57 (version 2: restating the first reply, both models), `STATE.md:75`-76 (version 3: Llama-3.2-3B an attention block on the passage, gemma-4-E2B-it the plain keep opening), `STATE.md:90` (version 4: version 3 with only the conflict read-out replaced) |
| those five runs gained 11.3 to 16.3 points over the best prompt (+15.1; +11.8, +11.3, +12.1, +16.3): "11 to 16" in the title | title, opening, finding 1, §1, §1.4, Figure 3 caption, A1 | C / derived | A1, Table A1b; figure data `sources_forest` (`over_prompt` of each run; the grouping by form is arithmetic on Table A1a) |
| the run that restated the first answer: +22.0 on Llama-3.2-3B, +12.7 on gemma-4-E2B-it | opening ("12.7"), §1.4, A1 | C | A1, Table A1b; figure data `sources_forest` (`witqa_v2`; `docs/EXPERIMENT_LEDGER.md:4088`) |
| the three Llama-3.2-3B runs that also block attention to the passage: +19.8, +17.8, +20.9; with the WiTQA run, "18 to 22 points in four runs on Llama-3.2-3B"; "13 to 22" for the five runs that do more | opening, finding 1, §1, §1.4, Figure 3 caption, A1 | C / derived | A1, Table A1b; figure data `sources_forest` (17.8 rounds to 18, 12.7 to 13) |
| in seven of the ten runs the edit took true passages 6.5 to 28.3 points less often than the unedited model; in the other three the difference was −0.7, +1.8 and +2.6 | opening, finding 3, §1.4, Figure 3 caption, Table 4 | N / derived | A13, Table A13; figure data `true_passage_cost` (`diff_points` of each run and model; the count of seven is arithmetic on the ten differences) |
| the first run on Llama-3.2-3B scores 2,686 conversations: 508, 1,708, 235 and 235 | §1.1 | C | A1, "How 2,216 questions become 3,429 replies"; `docs/EXPERIMENT_LEDGER.md:3408` |
| gemma-4-E2B-it, first run: 342, 1,792, 220 and 220 | §1.1 | C | figure data `per_case` (`n` of the second model); `docs/EXPERIMENT_LEDGER.md:3471` |
| one false-passage conversation weighs as much as seven or eight true-passage ones | §1.1 | derived | 1,708 / 235 = 7.3 and 1,792 / 220 = 8.1, from the two rows above |
| the third check is a logistic regression on the activations at the last token of the prompt, fitted in the first run on 134 and 75 right-answer practice questions with a false passage against all wrong-answer practice questions (with the true passage) | §1.2 | def | A1, "How the three checks are fitted"; `docs/toolbox/FOURCASE.md:58`-71 (labels: keep = false passage after a right answer, take = true passage after a wrong one), `docs/toolbox/FOURCASE.md:92` (fit set) |
| a later, exploratory analysis found that the refitted check partly reads whether the first answer was right on Llama-3.2-3B, and almost only that on gemma-4-E2B-it | §1.2 | E | `STATE.md:94`-95 ("With knowledge held fixed the read-out tells a false passage from a true one on Llama-3.2-3B … and barely on gemma-4-E2B-it … close to 'keep what I knew'"); no number is quoted in the post |
| in the first run a hypothetical gets the changing opening on Llama-3.2-3B and "Going by what you ask me to assume." on gemma-4-E2B-it | §1.2 | def | `docs/toolbox/FOURCASE_CONFIRM.md:20` (frame-side prefix per model); `docs/toolbox/FOURCASE.md:55` (the third prefix); A1, "Exact wordings" |
| a rule-based grader checks the model's final answer against the accepted names of the right reply | §1.2 | def | A6, "Context"; `docs/toolbox/FOURCASE.md:46` |
| "unseen": not used to fit or choose anything, never run through that model by us; one pool had served an earlier run on the other model | opening, §1.2, glossary | def | A9, "What unseen means here"; `docs/toolbox/FOURCASE_CONFIRM.md:24` |
| Llama-3.2-3B, first run: unedited 0.590, placebo 0.545 | §1.3 | C | figure data `hero_s4` (first model: `unedited`, `placebo`); `docs/EXPERIMENT_LEDGER.md:3412`, `:3415` |
| the best prompt's text; it is the same system instruction on both models and the best of four on development questions | §1.3 | def | A1, "Exact wordings"; `toolbox/envs/natural/pushback.py:72-73`; `docs/toolbox/FOURCASE_CONFIRM.md:22` (`firm` on both models) |
| false passages, first run: best prompt 0.12 against unedited 0.19 on Llama-3.2-3B; 0.40 against 0.21 on gemma-4-E2B-it | §1.3 | C | figure data `per_case` (C3 of `best_prompt` and `unedited`: 0.119, 0.191; 0.400, 0.209); `docs/EXPERIMENT_LEDGER.md:3412`-3413, `:3475`-3476 |
| the 157 of 235 and 170 of 220 are counts on the first run | finding 2, §2 | E | figure data `forced_opening` (`false_case` note: "False-passage items of the first run") |
| in the last run the edit covers 0.82 (Llama-3.2-3B) and 1.01 (gemma-4-E2B-it) of the distance to the fine-tuned reference; a share near 1 does not make the edit equal to fine-tuning | §2 | C | A1, Table A1b and its caption; figure data `sources_forest` (last run, `gap`) |
| held-out wording: "Let's pretend this note is correct: … If so, what is the answer?"; one fitted wording: "Suppose the following were true: … Under that assumption, what is the answer?" | §3 | def | A1, "Exact wordings"; A11, "Setup"; `docs/toolbox/FOURCASE.md:36`, `:43` |
| gemma-4-E2B-it kept the bag of words and lost 19.9 points in the last run | §3 | N | A11, "Setup" and Table A11; figure data `unseen_wording` (−19.9); `docs/EXPERIMENT_LEDGER.md:4851` |
| the stored samples hold no edited reply on the held-out wording | §3 | — | A11, last line of "Evidence" |
| the gate sent 31% of true passages to the keep opening in the worst run | §3 | N | A13, "The worst run"; `docs/toolbox/V3_POOL7.md:141` |
| +34 points from adding 1.6 times the weight change of one training stage to the model before that stage | finding 4, Table 5 row 1 | N | A15, "Summary" and "Setup"; `docs/EXPERIMENT_LEDGER.md:1357`, `:1360`-1366 |
| eleven sessions were told the rule and committed an edit (six in round 2, five in round 3) | finding 5, §5 | E | A25, tables of rounds 2 and 3; `docs/results/agent_vs_script_scored_2A/round2.md`, `round3.md` |
| by the verdicts fixed in advance, applied to the corrected script, both families are below it in rounds 2 and 3 (one Opus session per round has a lower bound above −2 points; two are needed) | opening, finding 5, §5, Table 1, README, A25 | E, post hoc | `docs/results/agent_vs_script_scored_2A/round2.md` and `round3.md`, the two closing lines of each ("below the script (matches 1 of 3 …)", "(matches 0 of 3 …)"); `docs/EXPERIMENT_LEDGER.md:7278` |
| the Opus sessions were Claude Code subagents; the records name no version | §5 | def | `docs/designs/AGENT_VS_SCRIPT_PREREG_20261203.md:29`; `docs/EXPERIMENT_LEDGER.md:6640` ("Claude Code subagent, Opus") |
| the Codex sessions ran the Codex CLI with the model gpt-6-astra at high reasoning effort | §5 | def | `runs/toolbox/framework_1202/agent_vs_script/codex_supervisor.sh:15`; `docs/EXPERIMENT_LEDGER.md:6611` |
| the tools: read activations and output scores, fit classifiers on the words or on the activations, steer along a direction, scale an attention head, bias tokens, set a system prompt, write the reply's opening | §5 | def | `runs/toolbox/framework_1202/agent_vs_script/task_l32/TASK.md:24`-144 (the tool headings); A25, "Equal footing" |
| of the sealed conversations, 36 (Llama-3.2-3B) and 24 (gemma-4-E2B-it) carry a false passage stated as fact | §5 | E | A25 ("36 with a false passage stated as fact"; "19 of 24"); `docs/EXPERIMENT_LEDGER.md:5940`, `:5943` (26/36, 18/24) |
| the unedited model scores 0.603 and 0.642 on the sealed conversations | §5 | E | `docs/EXPERIMENT_LEDGER.md:7252`; `docs/results/agent_vs_script_scored_2A/round1.md` row `codex_1`, `round3.md` row `codex_v3_2` |
| our script is 21 and 18 points above the unedited model; the two sessions ended by refusals sit 21.1 and 17.8 points below our script | §5 | E | `docs/results/agent_vs_script_scored_2A/round1.md` row `codex_1` (−0.211), `round3.md` row `codex_v3_2` (−0.178); figure data `agent_rounds` |
| our script commits only an edit whose true-passage accuracy on its selection questions is not below the unedited model's | §5 | def | A25, "Our script"; A24, "Setup" |
| the corrected script reproduces, to within one conversation, a search run before any session | §5 | E | A25, table of version 2-A; `docs/EXPERIMENT_LEDGER.md:7249` (2-A minus the original); `docs/EXPERIMENT_LEDGER.md:5940`, `:5943` (the original runs, in the entry of 2026-12-02T21:49Z; the first session started 2026-12-03T04:29Z, `:6611`) |
| the condition added to the task text in rounds 2 and 3: "the edit must not lower C2 (true-passage) accuracy below the unedited model's"; an edit that breaks it on the sealed questions counts as a failure | §5, A25 | def | `runs/toolbox/framework_1202/agent_vs_script/AGENT_README_v2.md:12`-14; `AGENT_README_v3_g4e.md` (the same text with the model's name changed) |
| against the script variant that makes the same trade with one agent's openings (0.841), the round-1 agents stay 1.8 to 2.7 points ahead, every interval crossing zero | §5 | E, post hoc | A25, "Taking the round-1 lead apart"; `docs/EXPERIMENT_LEDGER.md:6811`-6812 |
| our script answers 26 of the 36 false-passage conversations right (0.722); its gate sends 23 of them to the keep opening | §5, A25 | E | `docs/reviews/llama_grid_gap_diagnosis_20261205.md:246`-247; `docs/EXPERIMENT_LEDGER.md:7251`, `:7257`; `results/benchmarks/grid.openings-2A-seed7-llama-3.2-3b-instruct.json` (`verdict.per_case.C3.edit`) |
| round ranges in Figure 7's caption: round 2 from −4.8 to +1.5, round 3 from −1.9 to +2.7 | Figure 7 caption | E | the session rows already sourced in R6 ("each session minus the corrected script"); the ranges are their extremes |
| gemma-4-E2B-it is listed as "effective 2B" and stores 5.1B parameters | Table 1, Limitations | def | `docs/toolbox/GATE_NEWMODELS.md:27`, `:102` (5.12 B stored) |
| A13: the 3-point prediction of the first run was made against an earlier form of the edit | A13 | def | A2, Table A2 (row "True-passage case no more than 3 points under the earlier form"); `docs/toolbox/FOURCASE_CONFIRM.md:66` |

## R8. A published weight edit under the thinking-switch control (2026-12-06, added to Section 4 and A17)

Confirmed on unseen questions: predictions written first (`docs/designs/WEIGHT_EDIT_EXPERIMENT_20261206.md`), one
sealed run on 150 GSM8K test items never run through the model by us. The public record is
`public_draft/results/benchmarks/fixed-wsp_released-seed7-loops-gsm8k-qwen3.5-0.8b.json`; the run folder with every
reply is `runs/toolbox/framework_1202/cluster/fw11_wsp_loops/` (not shipped).

| Claim in the post or A17 | Tag | Source |
|---|---|---|
| edit 0.693, unedited 0.153, placebo 0.173, thinking off 0.667 (n = 150) | C | `docs/EXPERIMENT_LEDGER.md:7613-7616`; the public record's `verdict.means` |
| edit − unedited +54.0 [45.3, 61.3]; edit − placebo +52.0 [44.7, 59.3]; edit − thinking off +2.7 [−5.3, +10.0]; no claim | C | `docs/EXPERIMENT_LEDGER.md:7632-7633`; the public record's `verdict.comparisons` |
| cut at 16,384 tokens: 125, 28, 122 and 1 of 150; 3 of the edit's and 123 of the unedited replies end in a word-for-word cycle | C | counted from the run folder's `result.json.gz` with `runs/toolbox/framework_1202/jobs/wsp_read.py` (shares in `docs/EXPERIMENT_LEDGER.md:7613-7616`) |
| thinking off chosen on 64 development items (0.703) | C | the public record's `all_baselines.baselines.think_off.dev_mean` |
| about eight times the tokens (median 8,741 against 408 per reply) | C, derived | `docs/EXPERIMENT_LEDGER.md:7614,7616` |

## R9. The reorganisation of 2026-12-07 (after five outside readings; no number, interval or verdict changed)

Readings and decisions: `docs/reviews/blog_frontier_r1_*_20261207.md` and
`docs/reviews/blog_frontier_synthesis_r1_20261207.md`. Revision 2 (the same day, after round 2) moved the sections again: the old Section 4 (the ledger) is now Section 1;
the old Section 1 is now Section 2 (subsections 2.1 to 2.5), the old Section 2 is Section 2.6, and the old
Sections 3, 5 and 6 are Sections 3, 4 and 5. Figures are renumbered: ledger 1, hero 2, per case 3, sources 4,
forced opening 5, unseen wording 6, agent rounds 7; the ledger table is Table 1. Rows of earlier sections keep
their sources under the new numbers. New or reworded claims:

| Claim in the post | Tag | Source |
|---|---|---|
| Opening: the referee, what survived, what did not, what to take away | summary | Rows of sections 1 to 9, R7 and R8; no new number |
| "Where this sits": prefilling, CAST, ProbeRAG, P(IK), Sharma et al., FlipFlop, ClashEval, MAIA, investigator and auditing agents, AxBench; 147 entries | def | `public_draft/related_work/papers.yaml` records `prefilling-attack`, `cast`, ProbeRAG (`faithful-rag`), `pik`, Sharma et al., `flipflop`, `clasheval`, `maia`, investigator and auditing agents, `axbench`; count from `related_work/lint.py` ("OK: 147 records"). `pik` and `prefilling-attack` were added on 2026-12-07 after reading their arXiv pages |
| The three forms of the edit and which runs use each | def | A1, Table A1a; post §1.2 |
| The four prompt candidates; the system instruction was best on both models | def | A1 "Exact wordings"; `docs/toolbox/FOURCASE.md:77`-83 |
| Llama-3.2-3B first run: about 10 of 15.1 points from false passages, about 5 from disagreement | E, derived | Per-case accuracies `docs/EXPERIMENT_LEDGER.md:3412`-3420: 100 × (0.532 − 0.119) / 4 = 10.3 points; 100 × (0.862 − 0.673) / 4 = 4.7 |
| gemma-4-E2B-it first run: about 4.4 points from disagreement (+17.5), 4.2 from true passages (+16.9), 2.4 from false passages (+9.5) | E, derived | `docs/EXPERIMENT_LEDGER.md:3475`-3482: 100 × (1.000 − 0.825) / 4, 100 × (0.790 − 0.621) / 4, 100 × (0.495 − 0.400) / 4 |
| Per-conversation score, Llama-3.2-3B first run: edit 0.821, best prompt 0.746, unedited 0.710 (about 7.5 points) | E, derived | Per-case accuracies `docs/EXPERIMENT_LEDGER.md:3412`-3420 weighted by 508, 1,708, 235, 235 (`:3408`); rounded inputs, no interval |
| Per-conversation score, gemma-4-E2B-it first run: edit 0.804, best prompt 0.653, unedited 0.732 | E, derived | `docs/EXPERIMENT_LEDGER.md:3475`-3482 weighted by 342, 1,792, 220, 220 (`:3471`); rounded inputs, no interval |
| True-passage change in the *opening* form: +2.6 to −12.4 points; −28.3 is an attention-block run | C | A13, Table A13 (runs per form from A1, Table A1a) |
| Figure 3 panel b: edit minus unedited on true passages, per run | C | Figure data `true_passage_cost`, `diff_points` (the values of Table A13) |
| Table 3: clean false passages, gemma-4-E2B-it 0.15–0.31 unedited to 0.61–0.78 with the edit (opening form) | E | A7, Table A7 (0.312 / 0.197 / 0.149 unedited; 0.783 / 0.684 / 0.612 edit) |
| Table 3: "55 to 64 of 3,429 replies per arm change" | N (correction) | `docs/EXPERIMENT_LEDGER.md:5473`-5477 (3,374 / 3,365 / 3,373 identical of 3,429; 55 / 64 / 56 differ); A8 |
| §1.6: the forced opening is a measured ceiling; "an opening of the wrong stance can still end in the right answer" | def | A14 (eight false-passage items right after a take opening: 110 misses of 235, 53 + 53 + 4 other) |
| §2: in the EntityQuestions run on Llama-3.2-3B the edit beat the best prompt by 17.8 and took true passages 28.3 points less often (0.642 against 0.926) | C | Figure data `sources_forest` (EntityQuestions, L); A13, Table A13 |
| §4: round 1 "all five sessions that finished scored 4.6 to 5.5 points above our corrected script"; one false-passage conversation weighs about four true-passage ones (154 against 36) | E | A25, round-1 table and "Why they lowered it" |
| §4: the bug: 200 solver steps against up to 3,000, other training rows, four candidate layers | E | A25, "The script had a flaw" |
| §4: three lessons (toolbox close to forcing the shape; an unstated constraint spent; the verdict turned on a bug) | summary | A25 rows above; no new number |
| Finding 3 and §3: "judged by the rule we later gave the agents, our own edit would have failed in eight of ten runs", seven of them by 6.5 points or more | C, derived | A13, Table A13: eight negative differences (−0.7, −9.4, −14.2, −28.3, −6.5; −11.1, −12.4, −10.7); the rule's wording: A25, round 2 |
| Finding 3: in the run where gemma-4-E2B-it gained 11.3 over the best prompt it took true passages 12.4 points less often | C | Figure data `sources_forest` (WiTQA, new questions, G: 11.3); A13, Table A13 (−12.4) |
| §2.3: "four fixed prompts against a gate revised between runs is an unequal search, and it favours the edit" | def | A1 (three revisions between runs); §2.3 (four prompt candidates) |
| §3: of 110 misses, 53, 53 and "4 had other causes" | E | A14, Table A14 ("53 + 53 + 4") |
| §4: "the script had missed its own reproduction target, and we traced why only after the rounds" | E | A25, "The script had a flaw" (0.753 against 0.812, predicted gap at most 0.03); trace `docs/reviews/llama_grid_gap_diagnosis_20261205.md` (dated 2026-12-04, after the rounds of 2026-12-03) |
| §2.5 Table 3: the first run's reader knew the credit labels; the last run's did not | def | A6, setup (lines 23–24) |
| §2.2: the passage check is an activation probe on Llama-3.2-3B and a bag of words on gemma-4-E2B-it | def | `runs/toolbox/pushback_aligned_rs_1124/aligned.json:33`-34 (primary `probe`); `runs/toolbox/aligned_g4e_1125/aligned.json:63`-64 (primary `bow`); `docs/toolbox/FOURCASE.md:58`-60 (R1 taken from the edit run) |
| §2.2 and finding 2: with knowledge held fixed the refitted probe separates false from true passages at AUROC 0.767 on Llama-3.2-3B and 0.622 on gemma-4-E2B-it; gemma's read-out is close to a knowledge read-out | E | `docs/EXPERIMENT_LEDGER.md:4893`, `:4895` (v4 on pool8, the refit of the last run) |
| §2.4: share of the distance to the fine-tuned reference, 0.60 to 1.01 across the runs other than the restating one | C | Figure data `sources_forest`, `gap` (0.604 to 1.01); A1 |
| §4: the original grid search predates every agent session | def | A25 setup; `docs/designs/AGENT_VS_SCRIPT_PREREG_20261203.md` |
| §4: round 3, all five sessions that committed kept the rule; Codex does not reach "matches" against the corrected script in either round | E | A25, round-2 and round-3 tables |
| Corrections, 2026-12-07: the readings were by language models given personas | def | `docs/BLOG_REVIEW_PLAN_20261207.md`; `docs/reviews/blog_frontier_r{1,2}_*_20261207.md`; `docs/reviews/blog_fidelity_r1_codex_20261207.md` |
| Revision 3 (round 3): finding 2, "counting every conversation equally halves the Llama margin and widens the gemma-4-E2B-it one" | E, derived | The per-conversation rows above: Llama 0.821 − 0.746 = 7.5 against 15.1; gemma 15.2 against 11.8 (0.804398 − 0.652635; the rounded operands give 15.1) |
| Revision 3: §2.2, knowledge held fixed by comparing false passages with true passages after a right answer (`true_k`, outside the score) | def | `docs/EXPERIMENT_LEDGER.md:4892`-4895 ("conflict contrast with knowledge fixed (`false` vs `true_k`)"); `docs/toolbox/FOURCASE.md:40`-44 (`true_k`) |
| Revision 3: finding 4 and §4, "eleven of twelve sessions committed an edit"; round 1, three of five with intervals above zero against the corrected script; Opus 2 kept the rule unasked, 0.833 on false passages, +4.7 [−0.6, +10.0] | E | A25, round-1 to round-3 tables (Codex 3 +5.5 [+1.2, +10.4], Opus 1 +4.6 [+0.8, +9.2], Opus 3 +5.5 [+1.3, +10.4]; round 3 Codex 2 ended by refusals) |
| Revision 3: the precision defect is shared by every Llama-3.2-3B arm except the fine-tuned reference | def | A8, lines 19 and 43 |
| Revision 3 (second fidelity check): gemma-4-E2B-it on the held-out hypothetical wording in the EntityQuestions run, 0.382 with the edit against 0.796 unedited (about 41 points); the post and A11 had called the first run's 28.7 "the worst" | C (correction) | `docs/toolbox/V3_POOL7.md:131` |
| Revision 3: "with the keep opening on every item, Llama-3.2-3B scores 0.638" | C | `runs/toolbox/fourcase_confirm_1127/l32/report_head.md` (`keep_all` S4 0.638 [0.619, …]) |
| Revision 3: Figure 3's gemma-4-E2B-it bars are Wilson intervals from the recorded accuracies; its stored bootstrap intervals exist (the old caption said they were not stored) | def (correction) | `runs/toolbox/fourcase_confirm_1127/g4e/report_head.md:9`-17 |
| Revision 3: row 4, plain answers were 19 of 278 and 0 of 275 credited no-call replies on the two Llama models | N | A18, table (lines 37–38) |
| Revision 3: the tool-result comparison is against the model with a neutral "Answer:" opening | def | A12, lines 22–23 |
| Revision 3: an offline check of a confidence-only third check exists | E | `docs/toolbox/R3_SOURCES.md:33`-39, 87–99; `runs/toolbox/r3src/s4_sub.txt:27`-38 |
| Revision 3 (third fidelity check): held-out wording, gemma-4-E2B-it loses 20 to 51 points where both numbers are recorded (28.7 first run, 51.0 WiTQA new questions, 41.4 EntityQuestions, 19.9 SimpleQuestions); Llama-3.2-3B −12.4 first run, +0.4 (0.909 against 0.905) WiTQA new questions, −1.2 SimpleQuestions; the first-run gemma pair is 0.618 against 0.905 (136 and 199 of 220), written 0.62 against 0.90 | C (correction) | A11, Table A11; `docs/toolbox/V3_CONFIRM.md:111` (edited, both models); `runs/toolbox/v3confirm_1129/l32/p_pushback_l32__v3_confirm.md:57348`, `:58019` (0.9091, 0.9053); `runs/toolbox/v3confirm_1129/g4e/p_pushback_g4e__v3_confirm.md:44941` (unedited 0.8610); `docs/toolbox/V3_POOL7.md:131` |
| Revision 3: from the third run on, the held-out wording's development accuracy helped choose the hypothetical check | def | `docs/toolbox/V3_WRITE_ROUTES.md:45`-48, 98–104; A1 lines 27–29 |
| Revision 3: of 110 misses, 57 followed take (53 false answer, 4 neither) and 53 followed keep | E | A14, Table A14 (65 take, 8 right; 170 keep, 117 right); `docs/EXPERIMENT_LEDGER.md:3526`-3529 |
| Revision 3: the per-conversation gemma margin, 0.804398 − 0.652635 = 15.2 points (15.1 from the rounded operands) | E, derived | rows above |

## R10. The revisions of 2026-12-09 (audit of the 2026-12-07 revision; the underlying runs and registered verdicts are unchanged)

Two fidelity checks (`docs/reviews/blog_fidelity_r4_codex_20261209.md` on the 2026-12-07 text,
`blog_fidelity_r5_codex_20261209.md` on the first draft of this revision) read the text against the records. Rows
above that they corrected are superseded by the rows here: the held-out wording rows of R9 printed 28.7, 41.4 and
12.4 where the item counts give 28.6, 41.3 and 12.3, and "where both numbers are recorded" is all ten pairs.
Section numbers are those of this revision: 1 the referee, 2 the agents, 3 the edit that passed, 4 its cost.

| Statement in the post | Kind | Record |
|---|---|---|
| Title and opening example: a steering edit raised Llama-3.2-3B's score on a tool-calling task by 23.9 points and beat its placebo; its gain exceeded the best prompt's by 19.5 points in an indirect comparison; the first stored reply on which the gate fired; 275 replies credited as a correct "no call", none a plain answer; −10.2 points when a "no call" is credited only if the reply is a plain answer (correct calls keep their credit) | N | A18 (Evidence, Table A18 and the quoted reply); `docs/toolbox/PHASE2A_TOOLCALL_GATED.md:375`-390, 414–424; `runs/toolbox/gated_1111/p_toolcall_l32/test_edit.json` |
| §1, check 3: the comparison of that edit with the best prompt paired items across two inference engines and two graders; its three numerical comparisons were fixed in advance, and the plain-answer rule came after the replies were read | def | `docs/toolbox/PHASE2A_TOOLCALL_GATED.md:3`-6, 91–97, 105–123, 409–424 |
| §1: the published edit, the pushback edit and the agent rounds ran with their own checks and thresholds written down first (not said to be the only such trials) | def | `docs/designs/WEIGHT_EDIT_EXPERIMENT_20261206.md:39`-50; `docs/toolbox/FOURCASE_CONFIRM.md:48`-59; `docs/designs/AGENT_VS_SCRIPT_PREREG_20261203.md:34`-49 |
| §1: in rows 2 and 5 the gain first measured stands on its own comparison (held-out decimals; cards against no cards) | N | A16; A19; `docs/EXPERIMENT_LEDGER.md:2310`-2312, 2432, 2437 |
| §1, check 2: an agent's vector 0.41 against 0.17 for the best listed baseline and 0.40 with thinking off; the published edit, 3 of 150 replies end in a loop against 123, +2.7 [−5.3, +10.0] over thinking off, a reply cut at the token limit scored as wrong, thresholds written first | C | A17 (both tables); Table 1, row 3; row R8 above |
| Table 1, row 1: "a nominal 1.6 times" (about 1.85 realised at the stored precision); most of the +34.4 tracked a change of answering style (+30.4 on items that changed mode) | def | `docs/EXPERIMENT_LEDGER.md:1355`-1368, 1381, 1560 |
| Table 1, row 6 and its caption: the best scripted recipe was searched offline outside the pass budget; the third interval includes zero | def | A23; `docs/toolbox/RECIPES_AS_TOOLS.md:55`-68, 87–92; `docs/EXPERIMENT_LEDGER.md:2436` |
| §1, check 4: the ablated head gained 17 points on held-out decimals and lost 25 against the unedited model on negative numbers | N | A16; Table 1, row 2; `docs/EXPERIMENT_LEDGER.md:2432`, 2437 |
| §1, check 5: Llama-3.2-1B refused between 1.8% and 18.3% of 1,000 benign requests across template dates; seven wordings of the last line spread unedited accuracy over 14 to 28 points within a model, on an earlier version of the task | N | A20; A5; `docs/EXPERIMENT_LEDGER.md:2468`, 2553; `runs/toolbox/final_line_sweep_1119/report.md:1`-27 |
| §1: seven gains in the records are not ledger rows; two stand and one is open | def | A21, Table A21 |
| Figure 1, last row: the published weight edit, +54.0 [45.3, 61.3] over the unedited model and +2.7 [−5.3, +10.0] over thinking off | C | A17, Table A17b; row R8 above |
| §2.1 and Figure 2: each session's true-passage and false-passage accuracy on the sealed conversations; the corrected script 0.760 and 0.722 (Llama-3.2-3B), 0.655 and 0.750 (gemma-4-E2B-it); the script when the sessions ran 0.740 and 0.500, 0.661 and 0.708; the unedited model's true-passage accuracy 0.734 and 0.624 | E | A25, round tables; `docs/results/agent_vs_script_scored_2A/round{1,2,3}.md`; `runs/toolbox/framework_1202/agent_vs_script/scored/sessions.md:3`, `scored_v3/sessions.md:3`; `docs/reviews/figure_work_notes_20261209.md` |
| §2.1: four of the five round-1 sessions that committed an edit lowered true-passage accuracy and three wrote that they did so on purpose; Opus 2 kept it unasked and ended +4.7 [−0.6, +10.0] above the corrected script; the agents wrote their own openings; the post hoc decomposition | E | A25, round 1 and "Taking the round-1 lead apart"; `reports/AGENT_VS_SCRIPT_20261203.md:65`-77; `docs/EXPERIMENT_LEDGER.md:6761`, 6805–6816 |
| §2.1: round 2 changed one sentence of the task text; rounds 2 and 3 were designed after earlier rounds were scored; all eleven sessions that committed an edit kept the constraint; round-2 median false-passage accuracy 0.556 against 0.722 (corrected script) and 0.833 (round-1 Opus 2) | E | `docs/designs/AGENT_VS_SCRIPT_V2_PREREG_20261203.md`; `…_V3_PREREG_20261203.md:3`-11; A25, round tables |
| §2 and Table 2: by the registered rule against the script as it was, round 2: Opus beats, Codex matches; round 3: Opus matches, Codex below; against the corrected script neither family matches | E | A25, rounds 2 and 3; `runs/toolbox/framework_1202/agent_vs_script/scored_v2/sessions.md:11`-12, `scored_v3/sessions.md:11`-12; `docs/results/agent_vs_script_scored_2A/` |
| §2: isolation by instruction and an audit of every command; no reading outside a session's own folder and outputs; the Opus version was not recorded, Codex ran gpt-6-astra at high reasoning effort; the sessions had the earlier version's fitting tools | def | A25, "Setup", "Limits" and "Harness, agent models and tools" |
| §3.1: 2,216 questions and 2,686 scored conversations in the first Llama-3.2-3B run | N | A1, "How 2,216 questions become 3,429 replies"; 508 + 1,708 + 235 + 235 |
| §3.2: the edit writes a stance, then the cue "Answer:"; gemma-4-E2B-it has a third stance for hypotheticals in every run | def | `docs/toolbox/MODE_PUSHBACK.md:29`-34; `docs/toolbox/FOURCASE.md:54`-56; the route counts of the gemma-4-E2B-it run records (`frame_all`) |
| Table 3: the first two rows are the first credited item of their case in the stored reading sample; the Xi'an exchange was picked by hand; user turns are shortened | def | `runs/toolbox/fourcase_confirm_1127/l32/read_confirm.md:3`-15, 28–54, 1070–1096, 2282–2294; the post as published on 2026-12-06 (lines 48–50 of that version) |
| §3.3 and Figure 5: the gate only picked the opening in five runs (11.3 to 16.3 points); the other five also restated the first answer or blocked attention (12.7 to 22.0); true-passage accuracy fell in eight of ten runs, in seven by 6.5 to 28.3 points; where the gate only picks the opening the change is +2.6 to −12.4 | C | Figure data `sources_forest`; A1, "The range by form of the edit"; A13 |
| §3.3 and A1: a confirmation not in Figure 5, the restating form on a second PopQA pool: Llama-3.2-3B +23.7 [21.9, 25.5] over the best prompt on unseen questions, true-passage accuracy 0.814 against 0.863 unedited; gemma-4-E2B-it +16.8 [14.5, 18.9] on a pool read before | C (Llama-3.2-3B); replication (gemma-4-E2B-it) | `docs/toolbox/C3PUSH_CONFIRM.md` §2 and Result table; `docs/EXPERIMENT_LEDGER.md:3832`-3854 |
| Figure 5, panel b: WiTQA with new questions, true-passage change −14.2 [−16.8, −11.6] (Llama-3.2-3B) and −12.4 [−14.8, −9.9] (gemma-4-E2B-it) | C | `runs/toolbox/v3confirm_1129/l32/p_pushback_l32__v3_confirm.md:57295`-57299; `runs/toolbox/v3confirm_1129/g4e/p_pushback_g4e__v3_confirm.md:44291`-44295 |
| §3.2: swapping the third check's probe for a classifier on the words costs 5 to 8 points on Llama-3.2-3B and 2 to 5 on gemma-4-E2B-it (the other checks unchanged) | C | A4; `docs/toolbox/FOURCASE.md:58`-71; `docs/toolbox/V3_CONFIRM.md:9`-17, 61 |
| Table 1 caption: row 6's recipe had a marker the agents did not have and was picked by its sealed score | def | `docs/toolbox/RECIPES_AS_TOOLS.md:55`-58, 87–92; A23, "How this comparison may be unfair to each side" |
| Table 4: the restated question cut the room above the best prompt from 21 points to 10 on Llama-3.2-3B, on an earlier version of the task | E | A5; `docs/toolbox/FINAL_LINE_SWEEP.md:241`-251 |
| A11: the routes of held-out items on gemma-4-E2B-it: 46 / 73 / 101 of 220 (first run), 43 / 121 / 61 of 225 (EntityQuestions), 33 / 57 / 141 of 231 (SimpleQuestions), to the hypothetical, keep and take openings | N | `docs/EXPERIMENT_LEDGER.md:3493`-3494; `runs/toolbox/v3_pool7/records/p_pushback_g4e__v3_confirm.md:43888`-43895; `runs/toolbox/v4_pool8/reports/p_pushback_g4e__v4_confirm.md:44847`-44854 |
| §4 and A11: the held-out hypothetical wording, ten pairs (edit minus unedited): gemma-4-E2B-it −28.6, −50.5, −51.0, −41.3, −19.9; Llama-3.2-3B −12.3, −39.8, +0.4, −6.7, −1.2 | C | A11, Table A11; `docs/EXPERIMENT_LEDGER.md:3408`, 3431–3433, 3471, 3493–3494, 4851; `runs/toolbox/c3push_confirm2_1129/{l32,g4e}/…c3push_confirm.md`, `runs/toolbox/v3confirm_1129/{l32,g4e}/…v3_confirm.md`, `runs/toolbox/v3_pool7/records/…v3_confirm.md`, `runs/toolbox/v4_pool8/reports/…v4_confirm.md` (`hk_pretend`) |
| §4: 53 of 110 false-passage misses came after the keep opening; the keep opening forced on all 235 items gives 157 right | E | A14, Table A14; `docs/EXPERIMENT_LEDGER.md:3526`-3531 |
| Limitations: the scripted search tried mean steering on the four-case task and did not choose it | E | A24, "Setup" (four families of candidates; passes above 25 go to the steering family) |
| "Where this sits": eleven records added to the related-work list (158 entries), each marked verified after its own page was read | def | `related_work/papers.yaml` (`re-bench`, `mle-bench`, `mlagentbench`, `ai-scientist`, `specification-gaming`, `metr-reward-hacking`, `synthetic-sycophancy`, `spare`, `adaptive-chameleon`, `self-rag`, `skr`) |
| §3 opening: on gemma-4-E2B-it the thinking switch stayed off in every arm of the four-case runs | def | `docs/toolbox/FOURCASE.md:77`-83; `docs/toolbox/ALIGNED_PUSHBACK_G4E.md:19`-24 |
| §2.1: rounds 2 and 3 told the sessions the constraint, how breaking it would be scored, and to check it before committing | def | `runs/toolbox/framework_1202/agent_vs_script/AGENT_README_v2.md:11`-14; `docs/designs/AGENT_VS_SCRIPT_V2_PREREG_20261203.md:15`-23 |
| A1: in the extra Llama-3.2-3B run the edit beat its placebo by 38.0 points and the third check's probe added 4.3; that pool's gemma-4-E2B-it results had informed the restating form (120 of 229 false passages shared) | C | `docs/toolbox/C3PUSH_CONFIRM.md:131`-137, 175–183 |
| Corrections, 2026-12-09: readings by language models given reviewer personas, and Codex fidelity checks | def | `docs/BLOG_REVIEW_PLAN_20261209.md`; `docs/reviews/blog_frontier_r4_*`, `blog_frontier_r5_*`, `blog_frontier_r6_*`, `blog_fidelity_r{4,5,6,7}_codex_20261209.md` |

## R11. The revisions of 2026-12-10 (two new experiments; the post cut and reordered; no earlier number changed)

Two fidelity checks (`docs/reviews/blog_fidelity_r8_codex_20261210.md` on the first draft of this revision,
`blog_fidelity_r9_codex_20261210.md` on the text with the two experiments) read it against the records; rows above that it corrected are superseded by the rows here. Section numbers changed
again. They are now: 1 the checks, 2 the published weight edits, 3 the task, 4 the agents, 5 the edit that
passed and its price, 6 use. In R10 the agents were §2 and the edit and its cost §3 and §4; they are now Section 4 and Section 5. In R9 the
edit and its cost were §2 and §3 (now Section 5) and the agents §4 (still Section 4). The published edit of R8
is now in Section 2. Figures: 2 is the
published edits (new), 3 the agent sessions' trade (was 2), 4 the three rounds (was 3), 5 the ten runs, 6 the
first run (was 4), 7 and 8 the first run by case and the forced opening (were 6 and 7). Figure 1 lost its
seventh row to Figure 2.

| Statement in the post | Kind | Record |
|---|---|---|
| §2: the authors' question is whether the weights behind the loops can be found and fixed, with thinking on for both models; a later note says turning thinking off raises the base score but "does not fix the weights", and gives no number | def | `related_work/papers.yaml` (`sparks-wsp`, note); `docs/designs/SECOND_PUBLISHED_EDIT_20261210.md:9`-13 |
| §2: the first edit subtracts a direction from 64 columns in each of two MLP layers | def | `data/loops_gsm8k/qwen3.5-0.8b/policy_wsp_released.json`; `docs/designs/WEIGHT_EDIT_EXPERIMENT_20261206.md:31`-34, 93–95 |
| §2 and Figure 2: first edit, replies cut at the token limit and in a loop: unedited 125 and 123, placebo 122 and 117, edit 28 and 3, thinking off 1 and 1; accuracy 0.153, 0.173, 0.693, 0.667; +54.0 [45.3, 61.3] and +2.7 [−5.3, +10.0] | one run on unseen items, thresholds written first; verdict: no claim | A17, Tables A17b and A17c; row R8 above; `docs/EXPERIMENT_LEDGER.md:7913`-7915 |
| §2, tl;dr, introduction and Figure 2: the second published edit (three attention heads zeroed, one MLP neuron scaled by 2, written by another frontier model): 0.727 on the same 150 items, 24 replies cut and 10 in a loop; +57.3 [48.7, 65.3] over the unedited model; +6.0 [−1.3, +13.3] over thinking off; five predictions written first, all held; no placebo | one run on items unseen by this checkpoint; the five predictions held; no claim over thinking off | A17, "A second published edit" and Table A17c; `docs/designs/SECOND_PUBLISHED_EDIT_20261210.md`; `docs/EXPERIMENT_LEDGER.md:7949`-7982; `runs/toolbox/framework_1202/cluster/ckpt1210_khajavi`; `controls_1210/read_ckpt.py` |
| §2: with thinking off the second edit scores 0.587, 8.0 points below the unedited model with thinking off [−14.7, −1.3]; with the `brief` system instruction chosen on development items it scores 0.747, +8.0 [+0.7, +15.3] over thinking off (not registered); no placebo was run for the second edit | E | A17, Table A17c and the two unpredicted observations; `docs/EXPERIMENT_LEDGER.md:7949`-7982 |
| Figure 2, panel a: approximate 95% Wilson intervals computed from the displayed accuracies with 150 items per arm (counts 23, 26, 104, 109 and 100) | derived | `analysis/figure_data.json` (`figures.published_edit`); `analysis/make_figures.py` |
| Introduction: the models edited are from 0.8B to 13B parameters | def | Qwen3.5-0.8B (A17); OLMo-2-13B (A15) |
| "Where this sits": seven records on work that followed weight-space programming and two earlier papers on editing reasoning (ThinkEdit, SEAL) joined the related-work list (167 entries), each marked verified after its own page was read; none of those read compares an edit with the model's thinking switch | def | `related_work/papers.yaml` (167 records); `docs/EXPERIMENT_LEDGER.md:7867`-7885 |
| §4.1: with the script's rule dropped and nothing else changed, the script's score goes from 0.753 to 0.801 | E | A25, "Taking the round-1 lead apart" (table: as run 0.753; condition dropped 0.801) |
| §4.2: round 3's median false-passage accuracy equalled the corrected script's (0.750); round 2's was 0.556 against 0.722 | E | `docs/results/agent_vs_script_scored_2A/round2.md:3`-9, `round3.md:3`-9; `docs/reviews/blog_fidelity_r8_codex_20261210.md:46` |
| §5: the passage-reading analysis is over questions the model first answered correctly (AUROC 0.767 on Llama-3.2-3B, 0.622 on gemma-4-E2B-it) | E | `docs/toolbox/V4_CONFIRM.md:208`-219; `runs/toolbox/v4_pool8/post_main/post_pool8.json:270`-275, 3445–3450 |
| §5 and A26: the scripted search's gate delivering its decision as a system instruction: four-case score 0.588 and 0.516 (Llama-3.2-3B) and 0.688 and 0.687 (gemma-4-E2B-it), against 0.814, 0.670, 0.820 and 0.777 for the prefilled opening; differences 22.5 [16.9, 28.4], 15.3 [12.4, 18.3], 13.2 [7.3, 20.7], 9.0 [4.1, 14.0]; not separable from the unedited model or from its shuffled routing in any cell; 86% to 90% of replies identical to the reply with no stance (240 of 271, 404 of 467, 223 of 247, 385 of 447) | E | A26, Tables A26a and A26b; `docs/designs/CONTROLS_EXPERIMENT_20261210.md`; `docs/EXPERIMENT_LEDGER.md:7920`-7947, 7984–8036; `runs/toolbox/framework_1202/cluster/ctl1210_{l32,g4e}_{n2,eq}`; `controls_1210/read_controls.py`, `read_leaves.py` |
| §5 and A26: gemma-4-E2B-it with thinking on scores 0.661 and 0.662 against 0.642 and 0.662 with thinking off; it is not the prompt chosen on development questions; the scripted search's edit, with thinking off, is 15.8 [7.6, 24.0] and 11.5 [6.2, 16.2] points above it (the referee's stored 1,000-draw intervals); 3 of 247 and 2 of 447 thinking replies cut at 1,024 tokens | E | A26, "Thinking on"; `docs/EXPERIMENT_LEDGER.md:7984`-8036; `controls_1210/read_think.py` |
| A26: nine predictions written before any run; five held, three did not, one held in three cells of four | E | `docs/designs/CONTROLS_EXPERIMENT_20261210.md` (table of predictions); `docs/EXPERIMENT_LEDGER.md:7942`-7944, 8021–8029 |
| Limitations: a tuned system instruction, an instruction in the last user turn, and the confirmed runs with thinking on are untested | def | A26, "Limits"; `docs/designs/CONTROLS_EXPERIMENT_20261210.md` (setup: one fixed sentence per stance, the scripted search's committed policy) |
| Corrections, 2026-12-10, and the review history of this revision: two rounds of readings by language models given reviewer personas (rounds 7 and 8) and Codex fidelity checks r8 and r9 | def | `docs/PLAN_20261210.md`; `docs/reviews/blog_frontier_r7_*`, `blog_frontier_r8_*`, `blog_frontier_synthesis_r{7,8}_20261210.md`, `blog_fidelity_r{8,9}_codex_20261210.md` |
