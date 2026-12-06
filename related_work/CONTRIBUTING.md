# Contributing related work

Include research on model-inspecting controllers, editing and steering tools,
read-outs, merging, evaluation controls, and the three listed open directions.
Relevant negative results, precursor methods, benchmarks, and toolkits belong.
Decline duplicates, unnamed claims, generic product promotion, and work whose
required date cannot be supported by the source. Say in the pull request what you left out and why.

Add one record per work to papers.yaml; reuse it for repeated citations.
All fields below are required; subsection is only for controllers and tools.
direction, controls and ours are optional. Use existing taxonomy ids.

```yaml
- id: "short-unique-slug"
  title: "Exact source title"
  who: "First Author et al."
  date: "2026-01"
  venue: "arXiv"
  links:
    paper: "https://arxiv.org/abs/2601.00001"
  section: "tools"
  subsection: "steering"
  edit_site:
    - "activations"
  chosen_by: "scripted"
  judged_by: "not stated in notes"
  note: "One objective sentence explaining the work."
  verified: false
  start_here: false
  controls:
    - "prompt"
  in_this_repo: "not implemented here"
```

Replace every example placeholder with source-supported metadata and URLs.
Keep supplied date precision: YYYY, YYYY-MM, or YYYY-MM-DD. Use `links: {}`
without a URL, and `not stated in notes` for missing authors or venues.
Say in the pull request what the source did not let you check.

The three descriptive tags mean:
- edit_site: intervention target(s), from weights, activations, attention,
  decoding, prompt, merge, training, none; none means no specified edit target.
- chosen_by: agent (including RL), scripted search/rule, human, training
  (learned intervention or generator), or na (unspecified/not applicable).
- judged_by: the stated evaluation or controls in at most 14 words;
  use `not stated in notes` when the source gives no evaluation procedure.

Write one objective note sentence of at most 30 whitespace-separated words,
ending with a period. Avoid marketing words and unsupported claims.
verified means the notes confirm an opened page/title, not validated results.
Keep unchecked sources false; the renderer puts them in Not yet verified blocks.
At most eight records may be start_here; explain the choice in the pull request.
direction may be native-interpretability, neuron-level, or agentic-souping.

Three more fields tie the list to the map and to this repository's code.

- controls (optional): the comparisons that your judged_by text names, as a
  list drawn from `unedited` (the model before the edit: unsteered, unmodified,
  the source models of a merge, regular decoding for a decoding edit),
  `prompt` (a prompting baseline: system prompts, few-shot prompting),
  `placebo` (an uninformed look-alike of the edit or of its chooser: random
  directions, vectors, neuron or feature sets, shuffled or permuted labels,
  random search, magnitude-matched controls), `finetune` (fine-tuning, LoRA
  or supervised training as the comparison), `human` (human experimenters,
  experts or ratings) and `held_out` (held-out or unseen items or tasks).
  Add a value only when the judged_by text names that comparison. The field
  is a lower bound read from a 14-word summary: a value that is missing, or a
  record without the field, means "not stated in our summary". It never
  means "not done", and no field of a record says what a work left out.
  Leave the field out when the summary names none; an empty list is rejected.
- in_this_repo (required): the registered names of the built-in components
  that together perform the work's core operation, as a list, for example
  `read.mean_difference` and `steer.add_direction` for a difference-of-means
  steering vector, or `probe.fit_mean_difference`, `probe.score` and
  `grid.route` for an edit that a probe switches on. Name a component only
  when its documented behaviour (`ame describe NAME`) is that operation; a
  work's own data, models and numbers are never implied. Otherwise write the
  one string `not implemented here`. The lint and the tests reject a name that
  is not a registered built-in.
- ours (optional): `ours: true` marks a result of this repository. Such a
  record is placed on the map by the same rule as every other, has venue
  `this repository`, may have `links: {}`, and cannot be start_here.

The map (`assets/map/space_map.png`, described in `space/map.md`) is drawn
from these records. One record goes in one cell: the column of its first
listed edit_site and the row of its chosen_by. List the main site first.
New columns, rows or regions are not added by a pull request that adds a
work; propose them in an issue.

Use block mappings/lists, JSON-compatible double-quoted strings, and lowercase
booleans; other YAML syntax is rejected, including comments, anchors, tags,
and multiline scalars. Do not edit README.md, `space/map.md`,
`space/methods_in_code.md` or the files in `assets/map/`; they are generated.

Run from the repository root: `python3 related_work/lint.py`, then
`python3 related_work/render.py`, `python3 related_work/render_map.py`,
`python3 space/render_map_page.py` and `python3 space/render_methods.py`,
followed by the same four commands with `--check` and
`python3 -m unittest discover -s tests -t .` (or `make check`, which runs it).
Drawing the map needs matplotlib and Pillow; without them `render_map.py`
exits with code 4 and the test that compares the picture is skipped.

## How the first set was checked

The first records were drafted from reading notes and then checked on 2026-12-02 against each
work's own page (arXiv abstract, lab page or official repository): the title matches the page,
and `judged_by` describes the evaluation the page reports. Two drafted records were removed, one
withdrawn by arXiv and one with no readable primary page. Limits of that check: pages were read
through a summarising tool, long pages only in part, and `venue` was not checked against
proceedings. `judged_by` only says what a source reports; it never says what a work did not do.
If an entry misdescribes your work, open an issue or a pull request and we will correct it.
