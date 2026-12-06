"""Render the curated catalog; --check fails if the checked-in README is stale."""

import argparse
from pathlib import Path
import sys

try:
    from .catalog import (CONTROLS, DIRECTIONS, MAP_PAGE, ROOT, SECTIONS, SUBSECTIONS,
                          cell, cell_anchor, cell_label, load)
except ImportError:
    from catalog import (CONTROLS, DIRECTIONS, MAP_PAGE, ROOT, SECTIONS, SUBSECTIONS,
                         cell, cell_anchor, cell_label, load)

OURS_MARK = "★ *ours*"
METHODS_PAGE = "../space/methods_in_code.md"
MAP_ALT = ("A grid of the related work: columns say where an edit acts, rows say who chose it, "
           "each cell shows how many listed works fall in it, and this repository's own results are stars.")


def ordered(rows):
    # Unknown month/day sorts after known dates within the same year/month.
    return sorted(rows, key=lambda row: (row["date"], row["id"]), reverse=True)


def escape(text):
    for character in ("\\", "*", "_", "[", "]", "<", ">", "`"):
        text = text.replace(character, "\\" + character)
    return text


def where(row):
    """The entry's pointer into this repository's code: component names, or the words for none."""
    names = row["in_this_repo"]
    if isinstance(names, str):
        return names
    return ", ".join(f"[`{name}`]({METHODS_PAGE}#builtin-{name.replace('.', '-')})" for name in names)


def placement(row):
    """One line: the entry's cell on the map (a link), the comparisons its summary names, and the code."""
    site, chooser = cell(row)
    parts = [f"map: [{cell_label(site, chooser)}]({MAP_PAGE}#{cell_anchor(site, chooser)})"]
    if row.get("controls"):
        parts.append("comparisons named: " + ", ".join(c for c in CONTROLS if c in row["controls"]))
    parts.append(f"in this repository: {where(row)}")
    return " · ".join(parts)


def entry(row):
    links = " ".join(f"[{kind}]({row['links'][kind]})" for kind in ("paper", "code", "page")
                     if kind in row["links"])
    mark = ""
    if row.get("ours"):
        mark = f" {OURS_MARK}"
        links = (links + " [findings](../FINDINGS.md)").strip()
    return [
        f'<a id="{row["id"]}"></a>',
        "",
        f"- **{escape(row['title'])}**{mark} — {escape(row['who'])}, {escape(row['venue'])}, {row['date']}. {links}".rstrip(),
        f"  edited: {', '.join(row['edit_site'])} · chosen by: {row['chosen_by']} · judged by: {escape(row['judged_by'])}",
        f"  {placement(row)}",
        f"  {escape(row['note'])}",
        "",
    ]


def render(rows):
    lines = [
        "# Agentic model editing: curated related work", "",
        "Research on controllers that inspect, edit, or steer models, their intervention tools, and evaluation with controls.",
        "",
        "Generated from `papers.yaml`; verification reflects the source notes dated 2026-12-02, not a new check.",
        "",
        '<a id="map"></a>',
        "",
        f'<a href="{MAP_PAGE}"><img src="../assets/map/space_map.png" alt="{MAP_ALT}" width="850"></a>',
        "",
        f"Every entry names its cell on [the map of the space]({MAP_PAGE}): the first edit site it lists and who chose",
        "the edit. `comparisons named` lists the comparisons that our short `judged by` summary names; it is a lower",
        "bound, and a comparison that is missing from it is not stated in our summary, which is different from not done.",
        "`in this repository` names the built-in components that perform the work's core operation, or says",
        f"`not implemented here`; each name links to its row in [methods in code]({METHODS_PAGE}).",
        f"Entries marked {OURS_MARK} are this repository's own results, placed by the same rule.",
        "", "## Contents", "", "- [The map](#map)", "- [Start here](#start-here)",
    ]
    lines += [f"- [{title}](#{section})" for section, title in SECTIONS.items()]
    lines += ["- [Open directions](#open-directions)", "", "## Start here", ""]
    lines += [f"- [{escape(row['title'])}](#{row['id']})" for row in ordered(rows)
              if row["start_here"] and not row.get("ours")]
    lines += ["", "How entries are chosen, and how the first set was checked, is in [CONTRIBUTING.md](CONTRIBUTING.md).", ""]
    for section, title in SECTIONS.items():
        lines += [f'<a id="{section}"></a>', "", f"## {title}", ""]
        section_rows = [row for row in rows if row["section"] == section]
        verified = [row for row in section_rows if row["verified"]]
        if section in SUBSECTIONS:
            for sub, subtitle in SUBSECTIONS[section].items():
                lines += [f"### {subtitle}", ""]
                for row in ordered([row for row in verified if row["subsection"] == sub]):
                    lines += entry(row)
        else:
            for row in ordered(verified):
                lines += entry(row)
        unverified = [row for row in section_rows if not row["verified"]]
        if unverified:
            lines += ["### Not yet verified", "",
                      "These works need a source check; some links lead to indexes or secondary coverage.", ""]
            for row in ordered(unverified):
                lines += entry(row)
    lines += ["## Open directions", ""]
    for direction, title in DIRECTIONS.items():
        lines += [f"### {title}", ""]
        for row in ordered([row for row in rows if row.get("direction") == direction]):
            status = " — not yet verified" if not row["verified"] else ""
            lines += [f"- [{row['id']}](#{row['id']}){status}"]
        lines += [""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--data", type=Path, default=ROOT / "papers.yaml")
    parser.add_argument("--output", type=Path, default=ROOT / "README.md")
    args = parser.parse_args()
    try:
        rows = load(args.data)
        output = render(rows)
        if args.check:
            if not args.output.exists() or args.output.read_text(encoding="utf-8") != output:
                print("STALE: README differs; run python3 related_work/render.py", file=sys.stderr)
                return 1
            print("OK: README is up to date")
        else:
            args.output.write_text(output, encoding="utf-8")
            print(f"Rendered {len(rows)} records to {args.output.name}")
    except (ValueError, OSError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
