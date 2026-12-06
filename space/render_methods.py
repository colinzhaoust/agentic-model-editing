"""Write space/methods_in_code.md: where each listed method lives in this repository's code.

    python3 space/render_methods.py           write the page
    python3 space/render_methods.py --check   fail if the committed page is stale

The page is generated from related_work/papers.yaml (the `in_this_repo` field of every record) and from the
framework's registry in src/, so it cannot drift from either. A record points at components only when their
documented behaviour is the work's core operation; everything else says "not implemented here".
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO / "related_work"))

from catalog import (NOT_IMPLEMENTED, SECTIONS, SITE_LABELS, SITE_ORDER, SUBSECTIONS,  # noqa: E402
                     builtin_components, load, unknown_components)
from render import escape, ordered  # noqa: E402
from render_map import short_title  # noqa: E402

LIST = "../related_work/README.md"

# Shortest ways to run a group of components on the toy backend. A record gets every recipe whose `needs`
# are among its components (and none of `unless`). `shown` goes in the table; `language` and `code` are
# what tests/test_space.py executes, so every recipe on the page is known to run.
RECIPES = (
    dict(key="route", needs=({"grid.route"},), unless=set(),
         shown='in Python, `ame.run(problem="toy.habit", controller="grid.route", budget=25)`: fits the probe '
               "on practice items and switches the edit on by its score",
         language="python",
         code='import agentic_model_editing as ame\n'
              'result = ame.run(problem="toy.habit", controller="grid.route", budget=25)\n'
              'assert "route" in result["policy"]\n'),
    dict(key="steer", needs=({"read.mean_difference", "steer.add_direction"}, {"grid.steer"}), unless={"grid.route"},
         shown="`ame run` (the default run: `toy.habit` with the controller `grid.steer`, which reads a "
               "difference of means and searches the layer and the dose)",
         language="console", code="ame run --out run\n"),
    dict(key="head", needs=({"head.scale"},), unless=set(),
         shown="`ame run --policy '[{\"tool\":\"head.scale\",\"args\":{}}]'`",
         language="console", code="ame run --out run --policy '[{\"tool\":\"head.scale\",\"args\":{}}]'\n"),
    dict(key="agent", needs=({"external"},), unless=set(),
         shown='from the repository root, `python -c "from examples.agent_loop import main; main()"` '
               "(a stub agent that drives `ame serve`)",
         language="console", code='python -c "from examples.agent_loop import main; main()"\n'),
    dict(key="probe", needs=({"probe.fit_mean_difference", "probe.score"},), unless={"grid.route"},
         shown='in a session, `session.tools("probe.fit_mean_difference", prompts=..., labels=...)`, then '
               '`session.tools("probe.score", prompts=..., vector=...)`',
         language="python",
         code='from agentic_model_editing.session import Session\n'
              'from agentic_model_editing.backends.fake import FakeSubject\n'
              'from agentic_model_editing.problems import habit\n'
              'session = Session(FakeSubject(), habit())\n'
              'items = session.problem.items_by_split["practice"]\n'
              'probe = session.tools("probe.fit_mean_difference", prompts=[i.data["prompt"] for i in items],\n'
              '                      labels=[int(i.data["trigger"]) for i in items], layer=0)\n'
              'scores = session.tools("probe.score", prompts=[items[0].data["prompt"]], vector=probe["vector"], layer=0)\n'
              'assert scores[0] > probe["threshold"]\n'),
    dict(key="prefix", needs=({"reply.prefix"},), unless={"grid.route"},
         shown="as a policy step, `{\"tool\": \"reply.prefix\", \"args\": {\"text\": \"...\"}}`, inside the "
               "`above` or `below` branch of a route",
         language="python",
         code='from agentic_model_editing.policy import validate_policy\n'
              'validate_policy({"route": {"score": {"tool": "probe.score", "args": {"layer": 0, '
              '"vector": [0., 1.] + [0.] * 10}}, "threshold": 0.1, '
              '"above": [{"tool": "reply.prefix", "args": {"text": "Think: "}}], "below": []}})\n'),
)
STATUS_BUILT = "core operation built in; the work's own experiment is not reproduced here"
STATUS_OURS = "ours: components built in; the result itself is in FINDINGS.md"


def recipes_for(names):
    names = set(names)
    return [r for r in RECIPES if any(need <= names for need in r["needs"]) and not (r["unless"] & names)]


def call_form(name, card):
    """How to call one built-in, written from its registry card."""
    example = json.dumps(card["example"] or {})
    if len(example) > 60:   # name the arguments, leave the long values to the component's page
        example = "{" + ", ".join(f'"{key}": ...' for key in card["example"]) + "}"
    if card["category"] == "tool" and card["kind"] == "edit":
        return f'policy step `{{"tool": "{name}", "args": {example}}}`'
    if card["category"] == "tool":
        return f'`session.tools("{name}", ...)`, or `{{"action": "call", "name": "{name}", "args": ...}}` to `ame serve`'
    if card["category"] == "controller":
        if name == "external":
            return "`ame serve` (one JSON request per line)"
        if name == "fixed":
            return "`ame run --policy '[...]'`"
        if name == "replay":
            return '`"controller": {"name": "replay", "args": {"path": "trajectory.jsonl"}}` in a run config'
        return f'`ame run --controller {name}`'
    if card["category"] == "referee":
        return f'`"referee": "{name}"` in a run config, or `ame run --referee {name}`'
    if card["category"] == "problem":
        return f'`ame run --problem {name}`'
    if card["category"] == "grader":
        return f'`"grader": "{name}"` in a problem manifest'
    return f'by name, `{name}`, where a {card["category"]} is expected'


def title_link(row, short=False):
    star = "★ " if row.get("ours") else ""
    return f"{star}[{escape(short_title(row['title']) if short else row['title'])}]({LIST}#{row['id']})"


def render(rows, components):
    unknown = unknown_components(rows, components)
    if unknown:
        raise ValueError("in_this_repo names components that are not built in: " + "; ".join(unknown))
    implemented = [row for row in rows if row["in_this_repo"] != NOT_IMPLEMENTED]
    missing = [row for row in rows if row["in_this_repo"] == NOT_IMPLEMENTED]
    used = Counter(name for row in implemented for name in row["in_this_repo"])
    lines = [
        "# Where each listed method lives in this code", "",
        "Generated by `python3 space/render_methods.py` from `related_work/papers.yaml` and the component "
        "registry; do not edit by hand.", "",
        f"The [related-work list]({LIST}) has {len(rows)} entries. {len(implemented)} of them point at built-in "
        f"components of this repository, and {len(missing)} say `{NOT_IMPLEMENTED}`. A pointer means that the "
        "named components, as documented by `ame describe NAME`, perform the work's core operation on the toy "
        "backend or on a local model. It does not mean that the work's experiments, data or numbers are "
        "reproduced here, and this page repeats none of them. Entries marked ★ are this repository's own "
        f"results. The columns and rows these works sit in are on [the map](map.md); the terms are in "
        "[the glossary](glossary.md).", "",
        "## Listed works with components here", "",
        "| Work | Components | Shortest way to run it on the toy model | Status |", "|---|---|---|---|",
    ]
    for row in sorted(implemented, key=lambda r: (not r.get("ours", False), r["date"], r["id"])):
        names = row["in_this_repo"]
        found = recipes_for(names)
        if not found:
            raise ValueError(f"{row['id']}: no recipe covers {', '.join(names)}; add one to RECIPES")
        how = "; ".join(r["shown"] for r in found)
        lines.append(f"| {title_link(row)} | " + ", ".join(f"[`{n}`](#{anchor(n)})" for n in names)
                     + f" | {how} | {STATUS_OURS if row.get('ours') else STATUS_BUILT} |")
    lines += [
        "",
        "## Every built-in component", "",
        "All built-ins, including those that no listed work points at. Each name links to its page in "
        "[the catalogue](../docs/catalogue.md), with its parameters, its placebo and when not to use it; "
        "`ame describe NAME` prints the same card.", "",
        "| Built-in | Kind | What it does | How to call it | Listed works that point here | Status |",
        "|---|---|---|---|---|---|",
    ]
    for name, card in components.items():
        kind = card["category"] + (f" ({card['kind']})" if card["kind"] else "")
        works = [row for row in ordered(implemented) if name in row["in_this_repo"]]
        pointers = (f"{len(works)}: " + "; ".join(title_link(row, short=True) for row in works)) if works else "0"
        status = f"version {card['version']}"
        if card["category"] == "tool":
            status += "; backends " + ", ".join(card["backends"])
            if card["kind"] == "edit":
                status += "; placebo: " + (str(card["placebo"]).replace("_", " ") if card["placebo"]
                                           else "none declared, so no claim can rest on it")
        shown = f"[`{name}`](../{card['page']})" if card["page"] else f"`{name}`"
        lines.append(f'| <a id="{anchor(name)}"></a>{shown} | {kind} | {card["description"].splitlines()[0]} '
                     f"| {call_form(name, card)} | {pointers} | {status}; "
                     f"[source]({'../' + card['source']}#L{card['line']}) |")
    unused = [name for name in components if not used[name]]
    lines += [
        "",
        f"{len(components) - len(unused)} of the {len(components)} built-ins are pointed at by a listed work. "
        "No listed work points at: " + ", ".join(f"`{n}`" for n in unused) + ".", "",
        "## Not implemented here, by category", "",
        "Counts of listed works by the list's own sections.", "",
        "| Section of the list | Listed | With components here | Not implemented here |", "|---|---|---|---|",
    ]
    for section, title in SECTIONS.items():
        groups = [(title, [r for r in rows if r["section"] == section])]
        if section in SUBSECTIONS:
            groups += [(f"&nbsp;&nbsp;{subtitle}", [r for r in rows if r["section"] == section
                                                     and r.get("subsection") == sub])
                       for sub, subtitle in SUBSECTIONS[section].items()]
        for label, members in groups:
            here = sum(r["in_this_repo"] != NOT_IMPLEMENTED for r in members)
            bold = "**" if not label.startswith("&nbsp;") else ""
            lines.append(f"| {bold}{label}{bold} | {len(members)} | {here} | {len(members) - here} |")
    lines.append(f"| **All** | {len(rows)} | {len(implemented)} | {len(missing)} |")
    lines += ["", "The same count by column of [the map](map.md), the first listed edit site:", "",
              "| Where the edit acts | Listed | With components here | Not implemented here |", "|---|---|---|---|"]
    for site in SITE_ORDER:
        members = [r for r in rows if r["edit_site"][0] == site]
        here = sum(r["in_this_repo"] != NOT_IMPLEMENTED for r in members)
        lines.append(f"| {SITE_LABELS[site]} | {len(members)} | {here} | {len(members) - here} |")
    lines += [
        "",
        "The built-in edit tools act on the prompt, on activations, on one attention head, on next-token scores "
        "and on the opening of the reply. One more, `weights.remove_direction`, removes a direction from the MLP "
        "output weights of a layer for as long as it is applied; it is one primitive, and no listed work has it "
        "as its core operation. There is no built-in that rewrites stored facts, merges models or trains, so "
        "every work in those columns is listed as not implemented; [adding a tool](../docs/add-a-tool.md) is "
        "one decorated function, and [open questions](open_questions.md) names where to start.", "",
        "## The works that are not implemented here", "",
    ]
    for section, title in SECTIONS.items():
        members = ordered([r for r in missing if r["section"] == section])
        lines += [f"<details><summary>{title}: {len(members)}</summary>", ""]
        lines += [f"- {title_link(row)}" for row in members]
        lines += ["", "</details>", ""]
    return "\n".join(lines)


def anchor(name):
    return "builtin-" + name.replace(".", "-")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--output", type=Path, default=HERE / "methods_in_code.md")
    args = parser.parse_args()
    try:
        components = builtin_components()
        if components is None:
            raise ValueError("the framework in src/ is not importable")
        output = render(load(), components)
        if args.check:
            if not args.output.exists() or args.output.read_text(encoding="utf-8") != output:
                print("STALE: methods_in_code.md differs; run python3 space/render_methods.py", file=sys.stderr)
                return 1
            print("OK: methods_in_code.md is up to date")
        else:
            args.output.write_text(output, encoding="utf-8")
            print(f"Rendered {args.output.name}")
    except (ValueError, OSError, KeyError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
