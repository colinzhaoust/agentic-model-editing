"""Write space/map.md, the page around the map of the space, from papers.yaml and the component registry.

    python3 space/render_map_page.py           write the page
    python3 space/render_map_page.py --check   fail if the committed page is stale

The counts, the cells and the lists of works come from related_work/papers.yaml; the names of the columns, rows
and regions come from related_work/render_map.py, which draws the picture, so the page and the picture use the
same words. The sentences that define a column, a row or a region are the constants below. The sketch of the
three tags takes its alt text and caption from assets/sketches/CAPTIONS.md, and the list of open questions takes
each title and question from space/open_questions.md, so neither is copied by hand.
"""
import argparse
import html
import re
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO / "related_work"))

from catalog import (CHOOSER_LABELS, CHOOSER_ORDER, CONTROLS, SITE_LABELS, SITE_ORDER,  # noqa: E402
                     builtin_components, cell_anchor, cell_label, load)
from render import escape  # noqa: E402
from render_map import REFEREE_THREE, REGIONS, cells, level, mark_order, region_cells  # noqa: E402

LIST = "../related_work/README.md"
IMAGE = "../assets/map/space_map.png"
SKETCH = "S07"   # the sketch that teaches the three tags, shown above the map
CAPTIONS = REPO / "assets" / "sketches" / "CAPTIONS.md"
OPEN_PAGE = HERE / "open_questions.md"


def sketch_entry(key, captions_path=CAPTIONS):
    """Return (file relative to the repository, alt text, caption) of one sketch from CAPTIONS.md."""
    text = captions_path.read_text(encoding="utf-8")
    block = re.search(rf"^## {key} .*?(?=^## |\Z)", text, re.M | re.S)
    if not block:
        raise ValueError(f"{key} is not in {captions_path.name}")
    fields = dict(re.findall(r"^- \*\*([^*]+):\*\* (.+)$", block.group(0), re.M))
    try:
        return fields["File"].strip("`"), fields["Alt text"].strip(), fields["Caption"].strip()
    except KeyError as missing:
        raise ValueError(f"{key} in {captions_path.name} has no {missing} line") from None


def open_questions(page=OPEN_PAGE):
    """Return (anchor, title, question) for every direction on the open-questions page, in page order."""
    text = page.read_text(encoding="utf-8")
    parts = re.split(r'<a id="([a-z0-9\-]+)"></a>', text)
    found = []
    for anchor, body in zip(parts[1::2], parts[2::2]):
        title = re.search(r"^## (.+)$", body, re.M)
        question = re.search(r"\*\*The question\.\*\* (.+?)\n\n", body, re.S)
        if not (title and question):
            raise ValueError(f"open question {anchor}: no heading or no '**The question.**' paragraph")
        found.append((anchor, title.group(1).strip(), " ".join(question.group(1).split())))
    if not found:
        raise ValueError(f"no open questions found in {page.name}")
    return found


def shape_of_the_field(rows, grid, by_site, by_chooser):
    """The section 'The shape of the field, in counts': rows, columns, empty cells and the three comparisons."""
    total = len(rows)
    named = {c: sum(c in row.get("controls", ()) for row in rows) for c in REFEREE_THREE}
    all_three = [row for row in rows if level(row) == "full"]
    ours_all_three = sum(bool(row.get("ours")) for row in all_three)
    empty = sum(not members for members in grid.values())
    choosers = [c for c in sorted(CHOOSER_ORDER, key=lambda c: (-by_chooser[c], CHOOSER_ORDER.index(c)))
                if c != "na"]
    names = {"unedited": "the unedited model", "prompt": "a prompt baseline", "placebo": "a placebo"}
    judged = [f"{names[c]} in {named[c]}" for c in REFEREE_THREE]
    if ours_all_three == len(all_three) == 1:
        ours_note = ", and it is one of this repository's results"
    elif ours_all_three:
        ours_note = f", {ours_all_three} of them this repository's results"
    else:
        ours_note = ""
    return [
        "## The shape of the field, in counts", "",
        f"Counted from the tags of the {total} works in [the list]({LIST}), "
        f"{sum(bool(r.get('ours')) for r in rows)} of them this repository's own results. The map below draws the "
        "same counts.", "",
        f"- **Who chose the edit (rows).** {by_chooser['na']} of the {total} works "
        f"({round(100 * by_chooser['na'] / total)}%) study no chooser: they are methods, libraries, benchmarks and "
        f"critiques, on the shelf. Of the rest, {CHOOSER_LABELS[choosers[0]]} chose the edit in "
        f"{by_chooser[choosers[0]]}, " + ", ".join(f"{CHOOSER_LABELS[c]} in {by_chooser[c]}" for c in choosers[1:-1])
        + f" and {CHOOSER_LABELS[choosers[-1]]} in {by_chooser[choosers[-1]]}.",
        "- **Where the edit acts (columns).** Works per column, from left to right on the map: " + ", ".join(
            f"{SITE_LABELS[s]} {by_site[s]}" for s in SITE_ORDER) + ".",
        f"- **Empty cells.** {empty} of the {len(grid)} cells of the grid hold no work.",
        f"- **How it was judged.** Of the three comparisons this repository's referee asks of every edit, the "
        "summaries name " + ", ".join(judged[:-1]) + f" and {judged[-1]}. "
        f"{'Only ' if 10 * len(all_three) < total else ''}{len(all_three)} of the {total} "
        f"name{'s' if len(all_three) == 1 else ''} all three{ours_note}.", "",
        "The tags come from short summaries (the `judged_by` text is at most 14 words), so the comparison counts are "
        "a lower bound: a work that ran a placebo but whose summary does not say so counts as not naming one. The "
        "list is curated and the tags are ours, so the counts describe this list, not the whole literature.", "",
    ]


NUMBER_WORDS = ("No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten")


def open_question_lines(questions):
    count = NUMBER_WORDS[len(questions)] if len(questions) < len(NUMBER_WORDS) else str(len(questions))
    return [
        "## Open questions", "",
        f"{count} directions are open. Each one has, on [the open-questions page](open_questions.md), the "
        "works that exist, the pieces of this code to start from, and a first experiment that runs on the toy "
        "backend today, with its output.", "",
    ] + [f"- **[{title}](open_questions.md#{anchor}).** {question}" for anchor, title, question in questions] + [""]

# column -> (definition in at most three sentences, id of one example work in that column)
SITES = {
    "none": ("No edit is made: the work reads, explains, audits or measures a model. This is the list's tag "
             "`none`. Probes, interpretability agents, benchmarks and surveys are placed here.", "maia"),
    "prompt": ("The edit is text given to the model: a system instruction, in-context examples or a searched "
               "prompt. Nothing inside the model changes. In this repository the best prompt is also a control "
               "that every other edit has to beat.", "investigator-agents"),
    "activations": ("The edit changes hidden states during the forward pass: a direction is added, a component "
                    "is removed, a feature or a neuron is clamped. The weights stay as they are, so the edit can "
                    "be undone.", "caa"),
    "attention": ("The edit changes how strongly positions attend to each other, or scales what an attention "
                  "head writes.", "pasta"),
    "decoding": ("The edit acts on the output: it contrasts or biases next-token scores, or writes the first "
                 "words of the reply. A reply prefix is tagged here because the tag vocabulary has no closer "
                 "value.", "dola"),
    "weights": ("The edit rewrites parameters after training: a targeted update to stored facts, an adapter "
                "produced from a description, or values written by an agent.", "rome"),
    "merge": ("The edit combines the weights of several trained models into one model.",
              "evolutionary-merging"),
    "training": ("The property is put into the model by training; this is the list's tag `training`. It is not "
                 "a test-time edit, so the column is a margin of the map: adapters learned by gradient descent "
                 "and models trained so that they are easier to read or edit later.", "weight-sparse-transformers"),
}
# row -> (definition, id of one example work in that row)
CHOOSERS = {
    "human": ("A person set the edit by hand: fixed merge coefficients, or a unit picked in an interface.",
              "ties"),
    "agent": ("An LLM agent or a reinforcement-learning agent looked at the model through tools and chose the "
              "edit, or chose what to read.", "sparks-wsp"),
    "scripted": ("A fixed rule or a search with no language model in the loop chose the edit: a recipe, a grid, "
                 "an evolutionary or Bayesian search. This is the list's tag `scripted`.", "model-soups"),
    "na": ("No chooser is studied; this is the list's tag `na`. The work is a method, a library, a benchmark, a "
           "survey or a critique. These are the tools and the cautions that the other rows choose from.",
           "axbench"),
    "training": ("The edit, or the thing that produces it, was learned by gradient training: a trained "
                 "intervention, a hypernetwork that emits adapters, a trained auditor.", "reft"),
}
REGION_TEXT = {
    "Model merging": "Combining trained models: arithmetic set by hand, searches over merge recipes, and the "
                     "toolkits and benchmarks on the shelf.",
    "Interpretability and auditing agents": "Agents that read a model through tools to explain its parts or to "
                                            "find a hidden behaviour, without editing it.",
    "Agentic model editing with a referee": "Test-time edits from the prompt to decoding, chosen by a script or "
                                            "by an agent. This is where this repository's tools, controllers and "
                                            "referee act; the blue ground on the map marks it. One built-in tool "
                                            "lies outside it: `weights.remove_direction` edits weights while it is "
                                            "applied, in the column weights. The name describes "
                                            "this repository's approach, and the count is of every work placed in "
                                            "these cells.",
    "Weight-space programming": "Agents that read and write weights directly.",
    "Steering recipes": "Directions added to activations by a recipe, and on the shelf below them the libraries, "
                        "analyses and critiques of steering.",
    "Attention and decoding interventions": "Edits to attention and to the output distribution, as recipes and "
                                            "as methods on the shelf.",
    "Knowledge editing": "Scripted rewrites of stored facts in the weights.",
    "Read-outs and evaluation": "What can be read from a model and how results are checked: probes, benchmarks, "
                                "surveys and evaluation discipline.",
    "Learned controllers and adapters": "Whatever the site, the edit was learned by training.",
    "Open: built to be editable": "An open direction: models trained so that an agent can read and edit them. "
                                  "The cells above the training row in the last column are empty.",
    "Open: neurons as edit sites": "An open direction: single neurons, with descriptions, as the units an agent "
                                   "edits.",
    "Open: agents that merge": "An open direction: an agent that inspects models and chooses the merge.",
}
OPEN_ANCHORS = {
    "Open: built to be editable": "built-to-be-editable",
    "Open: neurons as edit sites": "neurons-as-edit-sites",
    "Open: agents that merge": "agents-that-merge",
}
# Where a built-in sits, by rule. A read tool sits in the column "read only". An edit tool sits in the column
# named by the first part of its name. A controller sits in the row of who chooses. Problems, referees,
# graders and other kinds are named by their role. A new edit-tool prefix or a new controller needs a line here.
EDIT_TOOL_COLUMN = {"prompt": "prompt", "steer": "activations", "head": "attention", "decode": "decoding",
                    "reply": "decoding", "weights": "weights"}
CONTROLLER_ROW = {"fixed": "human", "external": "agent", "grid.steer": "scripted", "grid.route": "scripted",
                  "grid.openings": "scripted",
                  "null": "scripted", "replay": "scripted"}
ROLE = {"problem": "a task with sealed questions, off the grid", "referee": "the judge, drawn as the fill of the marks",
        "grader": "scores one reply inside a problem, off the grid",
        "transform": "rewrites a prompt for a prompt baseline, in the column prompt",
        "backend": "runs the subject model (toy or Hugging Face), under every cell"}


def builtin_place(name, card):
    """Return (kind of place, value) for one built-in, or raise if the rules above do not cover it."""
    if card["category"] == "tool" and card["kind"] == "read":
        return "column", "none"
    if card["category"] == "tool":
        prefix = name.split(".")[0]
        if prefix not in EDIT_TOOL_COLUMN:
            raise ValueError(f"edit tool {name}: add its prefix to EDIT_TOOL_COLUMN in space/render_map_page.py")
        return "column", EDIT_TOOL_COLUMN[prefix]
    if card["category"] == "controller":
        if name not in CONTROLLER_ROW:
            raise ValueError(f"controller {name}: add it to CONTROLLER_ROW in space/render_map_page.py")
        return "row", CONTROLLER_ROW[name]
    if card["category"] not in ROLE:
        raise ValueError(f"{name}: add the kind {card['category']} to ROLE in space/render_map_page.py")
    return "role", ROLE[card["category"]]


# three ways in: (what the reader wants, built-in components, doc page, two works in the list, one sentence)
PATHS = (
    ("I want to steer a model", ("read.mean_difference", "steer.add_direction"), "../docs/quickstart.md",
     ("caa", "cast"),
     "Read a direction as a difference of mean activations, add it at one layer, and let `grid.steer` pick "
     "the layer and the dose."),
    ("I want to judge an edit", ("paired.three_number",), "../docs/results.md", ("axbench", "self-wsp"),
     "Score the edit, the unedited model, a placebo and the best prompt on the same sealed questions, and "
     "claim a gain only when the edit beats all three."),
    ("I want an agent to choose edits", ("external",), "../docs/llm-agents.md", ("maia", "sparks-wsp"),
     "Give an agent the same tools, pass budget and single confirmation as a scripted search, over JSON lines."),
)


def title_link(row):
    star = "★ " if row.get("ours") else ""
    return f"{star}[{escape(row['title'])}]({LIST}#{row['id']})"


def render(rows, components):
    by_id = {row["id"]: row for row in rows}
    grid = cells(rows)
    total = len(rows)
    ours = sum(bool(row.get("ours")) for row in rows)
    by_site = Counter(row["edit_site"][0] for row in rows)
    by_chooser = Counter(row["chosen_by"] for row in rows)
    filled = [key for key in grid if grid[key]]
    empty = [key for key in grid if not grid[key]]
    crowded = sorted(filled, key=lambda key: (-len(grid[key]), SITE_ORDER.index(key[0])))[:3]
    fills = Counter(level(row) for row in rows)
    inside = ("prompt", "activations", "attention", "decoding")
    agent_inside = sum(len(grid[(site, "agent")]) for site in inside)
    several = sum(len(row["edit_site"]) > 1 for row in rows)

    def cell_link(site, chooser):
        return f"[{cell_label(site, chooser)}](#{cell_anchor(site, chooser)})"

    sketch_file, sketch_alt, sketch_caption = sketch_entry(SKETCH)
    if not (REPO / sketch_file).is_file():
        raise ValueError(f"{sketch_file} named in CAPTIONS.md does not exist")
    questions = open_questions()
    places = {name: builtin_place(name, card) for name, card in components.items()}
    for site, (_, example) in SITES.items():
        if by_id[example]["edit_site"][0] != site:
            raise ValueError(f"example {example} is not in column {site}")
    for chooser, (_, example) in CHOOSERS.items():
        if by_id[example]["chosen_by"] != chooser:
            raise ValueError(f"example {example} is not in row {chooser}")

    lines = [
        "# The map of the space", "",
        "Generated by `python3 space/render_map_page.py` from `related_work/papers.yaml`; do not edit by hand.", "",
        "**The question.** Can a controller, an LLM agent or a scripted search, look inside a model through tools "
        "and find a test-time edit that makes it behave better than the best prompt does, within a fixed budget of "
        "forward passes? And which comparisons must such an edit win before the gain counts?", "",
        "Every work in [the related-work list](" + LIST + ") and every result of this repository is described by "
        "the same three tags: where the edit acts, who chose it, and how it was judged. The map below puts the "
        "first two on a grid and draws the third as the fill of a mark.", "",
        f'<img src="../{sketch_file}" alt="{html.escape(sketch_alt, quote=False).replace(chr(34), "&quot;")}" width="850">', "",
        f"*{sketch_caption}*", "",
        "On this page: [the shape of the field](#the-shape-of-the-field-in-counts) · "
        "[open questions](#open-questions) · [how to place a work](#how-to-place-a-work) · "
        "[the columns](#columns-where-the-edit-acts) · "
        "[the rows](#rows-who-chose-the-edit) · [the marks](#marks-how-it-was-judged) · [the regions](#regions) · "
        "[where this repository's built-ins sit](#where-this-repositorys-built-ins-sit) · "
        "[every cell](#every-cell) · [crowded and empty](#where-the-field-is-crowded-and-where-it-is-empty) · "
        "[where to start](#where-to-start). Next to it: [glossary](glossary.md), "
        "[methods in code](methods_in_code.md), [open questions](open_questions.md).", "",
    ]
    lines += shape_of_the_field(rows, grid, by_site, by_chooser)
    lines += [
        f'<img src="{IMAGE}" alt="A grid with eight columns for where an edit acts (read only, prompt, '
        "activations, attention, decoding, weights, merge, trained in) and five rows for who chose it (a human, an "
        "agent, a script, the shelf, training). Each cell shows how many listed works fall in it, one mark per "
        "work and up to three titles; outlines name the areas of the field, a blue ground marks where this "
        'repository works, and its own results are blue stars." width="850">', "",
        f"*The map. Of {total} listed works, {by_chooser['na']} sit on the shelf (a method or a critique with no "
        f"chooser studied) and {by_chooser['scripted']} were chosen by a script; an agent chose in "
        f"{by_chooser['agent']}, and in {agent_inside} of those the edit acts at test time between the prompt and "
        f"decoding, {sum(bool(r.get('ours')) for s in inside for r in grid[(s, 'agent')])} of them ours. "
        "One mark is one work, placed at its first listed edit site; a star is a result of this repository. The "
        "fill counts how many of three comparisons (unedited model, best prompt, placebo) our short summary of the "
        "work names: an open mark means \"not stated in our summary\", not \"not done\". The list is curated and "
        "the tags are ours.*", "",
    ]
    lines += open_question_lines(questions)
    lines += [
        "## How to place a work", "",
        "1. Take the first value of its `edit_site` tag: that is the column.",
        "2. Take its `chosen_by` tag: that is the row.",
        "3. Its mark is filled by how many of `unedited`, `prompt` and `placebo` its `controls` tag names: none, "
        "one or two, or all three.", "",
        f"No judgement is needed beyond the tags. {several} of the {total} works list more than one edit site; each "
        "is placed once, at the first site, and its section below names the others. The same rule places this "
        "repository's own results.", "",
        "## Columns: where the edit acts", "",
        "From left to right the columns follow a token through the model and then move toward permanence.", "",
    ]
    for site in SITE_ORDER:
        text, example = SITES[site]
        lines += [f"### {SITE_LABELS[site]}", "",
                  f"{text} Example: {title_link(by_id[example])}. {by_site[site]} works.", ""]
    lines += ["## Rows: who chose the edit", ""]
    for chooser in CHOOSER_ORDER:
        text, example = CHOOSERS[chooser]
        lines += [f"### {CHOOSER_LABELS[chooser]}", "",
                  f"{text} Example: {title_link(by_id[example])}. {by_chooser[chooser]} works.", ""]
    lines += [
        "## Marks: how it was judged", "",
        "Each record has a free-text `judged_by` summary of at most 14 words and, where that text names them, a "
        "`controls` list. The vocabulary is: " + ", ".join(f"`{c}`" for c in CONTROLS) + ". The map draws the "
        "three that this repository's referee requires of every edit (" + ", ".join(f"`{c}`" for c in REFEREE_THREE)
        + "); each entry of the list shows all that are named.", "",
        "| Mark | Meaning | Works |", "|---|---|---|",
        f"| open | our summary names none of the three | {fills['none']} |",
        f"| half | our summary names one or two | {fills['left']} |",
        f"| full | our summary names all three | {fills['full']} |", "",
        "The field is a lower bound read from a short summary. A missing value means \"not stated in our "
        "summary\"; it does not mean the comparison was not run, and the counts above describe our summaries, "
        "not the works.", "",
        "## Regions", "",
        "A region is a named block of cells. Solid outlines are areas of the field, the blue ground is where this "
        "repository works, and dashed outlines are open directions. Some cells belong to no region.", "",
    ]
    for region in REGIONS:
        members = region_cells(region)
        count = sum(len(grid[key]) for key in members)
        where = ", ".join(cell_link(*key) if grid[key] else cell_label(*key) for key in members)
        if len(members) > 4:
            where = f"{cell_label(*members[0])} to {cell_label(*members[-1])}"
        more = ""
        if region.name in OPEN_ANCHORS:
            more = f" See [open questions](open_questions.md#{OPEN_ANCHORS[region.name]})."
        sections = "; ".join(region.sections) if region.kind != "ours" else "the entries marked ★"
        lines += [f"### {region.name}", "",
                  f"{REGION_TEXT[region.name]}{more} Cells: {where}. {count} works. "
                  f"In the list: {sections}.", ""]
    lines += [
        "## Where this repository's built-ins sit", "",
        "Every built-in component has one place. A read tool sits in the column *read only*, an edit tool in the "
        "column of the site it changes, a controller in the row of who chooses, and problems, referees and "
        "graders are named by their role. `ame describe NAME` prints each one's card, and "
        "[the catalogue](../docs/catalogue.md) lists their pages.", "",
        "| Built-in | Kind | Place | What it does |", "|---|---|---|---|",
    ]
    order = {"column": 0, "row": 1, "role": 2}
    for name, (kind, where) in sorted(places.items(), key=lambda item: (
            order[item[1][0]], SITE_ORDER.index(item[1][1]) if item[1][0] == "column" else
            CHOOSER_ORDER.index(item[1][1]) if item[1][0] == "row" else 0, item[1][1], item[0])):
        card = components[name]
        shown = f"[`{name}`](../{card['page']})" if card["page"] else f"`{name}`"
        if kind == "column":
            place = f"column [{SITE_LABELS[where]}](#{SITE_LABELS[where].replace(' ', '-')})"
        elif kind == "row":
            place = f"row [{CHOOSER_LABELS[where]}](#{CHOOSER_LABELS[where].replace(' ', '-')})"
        else:
            place = where
        lines.append(f"| {shown} | {card['category']} | {place} | {card['description'].splitlines()[0]} |")
    lines += [
        "",
        "## Every cell", "",
        "Each number links to the works in that cell.", "",
        "| | " + " | ".join(SITE_LABELS[s] for s in SITE_ORDER) + " | all |",
        "|---|" + "---|" * (len(SITE_ORDER) + 1),
    ]
    for chooser in CHOOSER_ORDER:
        counts = [f"[{len(grid[(s, chooser)])}](#{cell_anchor(s, chooser)})" if grid[(s, chooser)] else "0"
                  for s in SITE_ORDER]
        lines.append(f"| **{CHOOSER_LABELS[chooser]}** | " + " | ".join(counts) + f" | {by_chooser[chooser]} |")
    lines.append("| **all** | " + " | ".join(str(by_site[s]) for s in SITE_ORDER) + f" | {total} |")
    lines.append("")
    for chooser in CHOOSER_ORDER:
        for site in SITE_ORDER:
            members = mark_order(grid[(site, chooser)])
            if not members:
                continue
            lines += [f'<a id="{cell_anchor(site, chooser)}"></a>', "",
                      f"#### {cell_label(site, chooser)}", "",
                      f"{len(members)} work{'s' if len(members) != 1 else ''}; tags `edit_site: {site}`, "
                      f"`chosen_by: {chooser}`.", ""]
            for row in members:
                extra = []
                if len(row["edit_site"]) > 1:
                    extra.append("also edits: " + ", ".join(SITE_LABELS[s] for s in row["edit_site"][1:]))
                if row.get("controls"):
                    extra.append("comparisons named: " + ", ".join(c for c in CONTROLS if c in row["controls"]))
                lines.append(f"- {title_link(row)}" + (f" ({'; '.join(extra)})" if extra else ""))
            lines.append("")
    agent_row = ", ".join(f"{len(grid[(s, 'agent')])} {SITE_LABELS[s]}" for s in SITE_ORDER if grid[(s, 'agent')])
    agent_empty = ", ".join(SITE_LABELS[s] for s in SITE_ORDER if not grid[(s, "agent")])
    column_training = sum(len(grid[("training", c)]) for c in CHOOSER_ORDER if c != "training")
    lines += [
        "## Where the field is crowded and where it is empty", "",
        "These are counts of this list, which is curated, with tags that are ours; they describe the list, not "
        "the literature.", "",
        "- **Crowded.** " + "; ".join(f"{cell_link(*key)} holds {len(grid[key])}" for key in crowded)
        + f". Together these three cells hold {sum(len(grid[k]) for k in crowded)} of the {total} works.",
        f"- **Who chooses.** {by_chooser['na']} works study no chooser, {by_chooser['scripted']} use a script, "
        f"{by_chooser['agent']} an agent, {by_chooser['training']} training and {by_chooser['human']} a human.",
        f"- **The agent row.** Its {by_chooser['agent']} works are: {agent_row}. It has no entry under: "
        f"{agent_empty}.",
        f"- **Empty cells.** {len(empty)} of the {len(grid)} cells have no entry. Outside the training row the "
        f"column *trained in* holds {column_training} works: in this list nobody but training chooses what is "
        "trained in.",
        f"- **Ours.** {ours} of the {total} entries are results of this repository, placed by the same rule: "
        + ", ".join(f"{sum(bool(r.get('ours')) for r in grid[key])} in {cell_link(*key)}"
                    for key in sorted(filled, key=lambda k: (CHOOSER_ORDER.index(k[1]), SITE_ORDER.index(k[0])))
                    if any(r.get("ours") for r in grid[key])) + ".",
        "",
        "## Where to start", "",
    ]
    for want, names, doc, works, sentence in PATHS:
        for name in names:
            if name not in components:
                raise ValueError(f"path names {name}, which is not a registered built-in")
        if not (HERE / doc).is_file():
            raise ValueError(f"path names {doc}, which does not exist")
        lines += [f"### {want}", "",
                  f"{sentence} Built in: " + ", ".join(f"`{n}`" for n in names)
                  + f" (`ame describe {names[-1]}`). Read: [{Path(doc).name}]({doc}). "
                  "From the list: " + " and ".join(title_link(by_id[w]) for w in works) + ".", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--output", type=Path, default=HERE / "map.md")
    args = parser.parse_args()
    try:
        components = builtin_components()
        if components is None:
            raise ValueError("the framework in src/ is not importable")
        output = render(load(), components)
        if args.check:
            if not args.output.exists() or args.output.read_text(encoding="utf-8") != output:
                print("STALE: map.md differs; run python3 space/render_map_page.py", file=sys.stderr)
                return 1
            print("OK: map.md is up to date")
        else:
            args.output.write_text(output, encoding="utf-8")
            print(f"Rendered {args.output.name}")
    except (ValueError, OSError, KeyError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
