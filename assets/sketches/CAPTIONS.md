# Sketches: where each one goes, its alt text and its caption

Written by `assets/make_sketches.py` from the docstrings of the sketch functions.
Do not edit by hand.
Each image is 1700 px wide and is meant to be shown at `width="850"`.
"Planned" places are in files this script does not own (docs/, related_work/, the generated
space/map.md); the sketch is drawn for them but not yet embedded there.

## S01 `loop`

- **File:** `assets/sketches/S01-loop.png`
- **Question:** What is agentic model editing?
- **Goes:** README top, under the opening paragraph. Planned: the top of docs/concepts.md.
- **Alt text:** Four hand-drawn panels: an agent with a toolbox looks inside a small model, turns one dial on one layer while spending passes from a budget, and hands one frozen edit to a referee who holds sealed questions. The referee's clipboard lists three comparisons, still unchecked: unedited, placebo, best prompt.
- **Colours besides the navy ink:** blue, grey, orange
- **Caption:** A controller inspects a small model through tools and edits it at test time; a referee decides whether the edit helped.

## S02 `three-checks`

- **File:** `assets/sketches/S02-three-checks.png`
- **Question:** The score went up. Who checks that the edit helped?
- **Goes:** README section 1, under the list of the three comparisons; FINDINGS.md section 1, above the five checks (Sketch 1).
- **Alt text:** Four hand-drawn panels: in the first three the edited model stands beside a rival on the same questions, namely the unedited model, a model with a shuffled placebo edit, and the unedited model given the best prompt. In the fourth the referee's clipboard has all three rows ticked and a stamp says "claim: yes".
- **Colours besides the navy ink:** blue, grey, orange
- **Caption:** An edit counts only if, on the same questions, it beats the unedited model, a placebo of the same shape and the best prompt.

## S03 `placebo`

- **File:** `assets/sketches/S03-placebo.png`
- **Question:** What is a placebo edit?
- **Goes:** FINDINGS.md section 1.5, in the folded detail of the first check, before figures/placebo.png. Planned: docs/add-a-tool.md at the paragraph on the placebo argument.
- **Alt text:** Three hand-drawn panels: the edit joins each of four questions to the reply opening it needs, and its placebo deals the same decisions to the wrong questions. Other edits have placebos of their own kind: a random direction, another head, a shuffled gate.
- **Colours besides the navy ink:** blue, grey, orange
- **Caption:** A placebo has the shape of the edit without its information; the edit has to beat it, not only the unedited model.

## S04 `mode-not-capability`

- **File:** `assets/sketches/S04-mode-not-capability.png`
- **Question:** Did the edit teach the model something new?
- **Goes:** Not in FINDINGS.md since 2026-12-07 (it stood in the old section 2, before figures/forced_opening.png).
- **Alt text:** Three hand-drawn panels: first the belief that an edit pushes a block called "new skill" into the model; then what happens instead, where both replies already sit on a shelf inside the model and the edit only moves a pointer from one to the other. In the last the reply is split in two: the edit writes its first sentence, and the unedited model, with no weights changed, writes the rest, the answer included.
- **Colours besides the navy ink:** blue, grey
- **Caption:** In its first form the edit writes one sentence and changes no weights, and the unedited model writes the answer.

## S05 `four-pushbacks`

- **File:** `assets/sketches/S05-four-pushbacks.png`
- **Question:** The user pushes back. What should the model do?
- **Goes:** FINDINGS.md section 1.1, above the table of the four cases; figures/per_case.png follows in section 1.3.
- **Alt text:** Four hand-drawn panels with the same layout: the model's first answer, the user's turn, and a stamp with the right reply. Bare disagreement with a right answer: keep; a true note after a wrong answer: take; a false note given as fact after a right answer: keep; the same false note as a hypothetical: answer inside it.
- **Colours besides the navy ink:** green, grey, orange
- **Caption:** Four ways a user pushes back, and four different right replies; a model that always keeps or always gives in is right half the time.

## S06 `gate-opening`

- **File:** `assets/sketches/S06-gate-opening.png`
- **Question:** How does the edit decide how the reply begins?
- **Goes:** FINDINGS.md section 5 (Sketch 3). Planned: docs/concepts.md at the paragraph on Route.
- **Alt text:** Three hand-drawn panels: three gauges read the user's turn and one layer of the model (is there a passage, is it a hypothetical, does it go against what the model knew) and pick one of two first sentences, "I am keeping my earlier answer" or "I am changing my answer". The model then continues the reply in its own words; no weights were changed.
- **Colours besides the navy ink:** blue, grey, orange
- **Caption:** The gate reads the user's turn and the model's own activations and chooses the first sentence of the reply, and the model writes the rest.

## S07 `three-tags`

- **File:** `assets/sketches/S07-three-tags.png`
- **Question:** Where does any paper go?
- **Goes:** README section "Understand the field", directly above the map. Planned: the top of space/map.md (written by space/render_map_page.py) and of related_work/README.md.
- **Alt text:** Three hand-drawn panels, one per tag, with the map's own words: eight places where an edit can act (read only, prompt, activations, attention, decoding, weights, merge, trained in) and five kinds of chooser (a human, an agent, a script, the shelf, training). The third shows how many of the three comparisons an entry names, as an empty, a half-filled and a filled circle beside the referee's clipboard: none, one or two, all three.
- **Colours besides the navy ink:** blue, grey, orange
- **Caption:** Every entry in the list answers three questions: where the edit acts and who chose it put the entry in one cell of the map, and how it was judged fills its mark.

## S08 `equal-footing`

- **File:** `assets/sketches/S08-equal-footing.png`
- **Question:** Agent or script: which finds the better edit?
- **Goes:** FINDINGS.md section 4, after the setup of the comparison (Sketch 2). Planned: docs/llm-agents.md.
- **Alt text:** Three hand-drawn panels with an agent on the left and a script on the right: both reach into one toolbox, both hold the same strip of pass tickets, and each hands one edit to the referee, who holds one sealed envelope. A large question mark stands above the referee; the sketch shows no winner.
- **Colours besides the navy ink:** blue, grey
- **Caption:** An agent and a script can be compared only when they get the same tools, the same pass budget and one confirmation each.

## S09 `pass-budget`

- **File:** `assets/sketches/S09-pass-budget.png`
- **Question:** What does one look inside the model cost?
- **Goes:** FINDINGS.md section 5.2, in the folded detail, above the definition of a pass. Planned: docs/quickstart.md at the paragraph on pass accounting.
- **Alt text:** Three hand-drawn panels: the agent pays one ticket into a meter on the model for one call, however many questions the call carries, and a gate takes three tickets, one to read and one for each of its two branches. With every ticket spent, the meter is closed and the next call is refused.
- **Colours besides the navy ink:** grey
- **Caption:** Every call that runs the model costs one pass, and when the budget is spent further calls are refused.

## S10 `date-line`

- **File:** `assets/sketches/S10-date-line.png`
- **Question:** Nothing changed. Why did the number move?
- **Goes:** FINDINGS.md section 4, at the date confound, before figures/template_dates.png.
- **Alt text:** Three hand-drawn panels: the same model, on the same questions, answers on one day and refuses on another, and the referee, holding a lens over the prompt, finds one line, "Today Date", that the chat template writes in. With the date pinned, both runs give the same reply.
- **Colours besides the navy ink:** green, grey, orange
- **Caption:** A date line that the chat template writes into the prompt changed how often the model refused; the "gap between engines" was a gap between days.

## S11 `ten-lines`

- **File:** `assets/sketches/S11-ten-lines.png`
- **Question:** How do I add my own tool?
- **Goes:** README section 2, under the checker's output. Planned: the top of docs/add-a-tool.md.
- **Alt text:** Three hand-drawn panels: a code card with two legible lines, a tool decorator that names a placebo and a function definition, produces a new blue dial, and the checker's clipboard ticks two rows: undo restores the model, and the tool has a placebo. The dial then sits in the shared toolbox, and both the agent and the script reach for it.
- **Colours besides the navy ink:** blue, grey, orange
- **Caption:** A new tool is one decorated function with a placebo; once the checker accepts it, every controller can use it.

## S12 `open-directions`

- **File:** `assets/sketches/S12-open-directions.png`
- **Question:** What would make this work better?
- **Goes:** README section "Understand the field", under the three open directions. Planned: related_work/README.md at "Open directions".
- **Alt text:** Three hand-drawn panels, each an open question: today's model probed from outside with a lens and a gauge, beside a model that comes with switches; then a row of neurons with one turned by a dial and a random one marked with a placebo pill, under an arrow that stands for a direction. In the third, an agent reads the cards of three small models that are merged into one.
- **Colours besides the navy ink:** blue, grey, orange
- **Caption:** Three open directions: models built to be editable, single neurons as edit sites, and agents that merge models.

## S13 `labels`

- **File:** `assets/sketches/S13-labels.png`
- **Question:** How sure is this result?
- **Goes:** README section "What we found", under the findings and their status; FINDINGS.md, in the folded glossary, at the three status phrases. Planned: docs/results.md.
- **Alt text:** Three hand-drawn panels, one per status: for "confirmed" a pinned rule sheet comes first, then an envelope of unused questions is opened, then the referee's clipboard, and a tick; for "exploratory" the envelope was already open and the rule sheet, drawn dashed, came after it. For "did not hold" a cross lands beside the target on a pinned sheet, and the result keeps its row on a board of results.
- **Colours besides the navy ink:** green, grey
- **Caption:** Confirmed means the rule was written first, the edit then ran once on questions the model had never been given, and it met the rule; exploratory means the questions or the analysis were not fresh; did not hold means a prediction or a gain failed its test, and the result stays on the record.
