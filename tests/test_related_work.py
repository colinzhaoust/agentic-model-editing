import copy
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from related_work.catalog import (CHOOSER_ORDER, CONTROLS, DIRECTIONS, NOT_IMPLEMENTED, ROOT, SECTIONS,
                                  SITE_ORDER, builtin_components, cell, cell_anchor, load, parse_yaml,
                                  unknown_components, validate)
from related_work.render import OURS_MARK, ordered, render


def dump(rows):
    """Write test copies using the same documented YAML subset as contributors."""
    lines = []
    for row in rows:
        for index, (key, value) in enumerate(row.items()):
            prefix = "- " if index == 0 else "  "
            if isinstance(value, dict):
                lines.append(f"{prefix}{key}:" + ("" if value else " {}"))
                lines.extend(f"    {k}: {json.dumps(v)}" for k, v in value.items())
            elif isinstance(value, list):
                lines.append(f"{prefix}{key}:")
                lines.extend(f"    - {json.dumps(v)}" for v in value)
            else:
                lines.append(f"{prefix}{key}: {json.dumps(value)}")
        lines.append("")
    return "\n".join(lines)


class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = load()

    def command(self, script, *args):
        return subprocess.run([sys.executable, str(ROOT / script), *map(str, args)],
                              capture_output=True, text=True, cwd=ROOT.parent)

    def test_catalog_passes_lint(self):
        result = self.command("lint.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"OK: {len(self.rows)} records", result.stdout)
        for section in SECTIONS:
            self.assertIn(f"{section}:", result.stdout)

    def test_readme_is_up_to_date(self):
        result = self.command("render.py", "--check")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((ROOT / "README.md").read_text(), render(self.rows))

    def test_stale_and_missing_readme_fail_without_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "README.md"
            result = self.command("render.py", "--check", "--output", path)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(path.exists())
            path.write_text("stale\n")
            result = self.command("render.py", "--check", "--output", path)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(path.read_text(), "stale\n")
            self.assertEqual(self.command("render.py", "--output", path).returncode, 0)
            self.assertEqual(self.command("render.py", "--check", "--output", path).returncode, 0)

    def test_corrupted_copies_fail_schema_checks(self):
        cases = [
            ("unknown key", "surprise", "bad", "unknown keys"),
            ("bad id", "id", "Bad Slug", "slug"),
            ("bad section", "section", "other", "section"),
            ("bad subsection", "subsection", "other", "subsection"),
            ("bad direction", "direction", "other", "direction"),
            ("bad chooser", "chosen_by", "robot", "chosen_by"),
            ("bad site", "edit_site", ["neurons"], "edit_site"),
            ("empty sites", "edit_site", [], "edit_site"),
            ("repeated site", "edit_site", ["weights", "weights"], "edit_site"),
            ("mixed none", "edit_site", ["none", "weights"], "edit_site"),
            ("scalar site", "edit_site", "weights", "edit_site"),
            ("bad date format", "date", "January 2026", "date"),
            ("bad date precision", "date", "2026-1-01", "date"),
            ("bad month", "date", "2026-13", "date"),
            ("bad day", "date", "2025-02-29", "date"),
            ("bad year", "date", "0000", "date"),
            ("bad link key", "links", {"video": "https://example.org"}, "links key"),
            ("bad link type", "links", "https://example.org", "links"),
            ("relative URL", "links", {"paper": "/paper"}, "URL"),
            ("bad scheme", "links", {"paper": "javascript:alert(1)"}, "URL"),
            ("missing host", "links", {"paper": "https:///paper"}, "URL"),
            ("URL whitespace", "links", {"paper": "https://example.org/a b"}, "URL"),
            ("URL port", "links", {"paper": "https://example.org:bad"}, "URL"),
            ("URL escape", "links", {"paper": "https://example.org/%ZZ"}, "URL"),
            ("long note", "note", " ".join(["word"] * 31) + ".", "30 words"),
            ("missing period", "note", "A note", "period"),
            ("multiple sentences", "note", "First sentence. Second sentence.", "one sentence"),
            ("long judgement", "judged_by", " ".join(["word"] * 15), "14 words"),
            ("empty title", "title", "", "nonempty"),
            ("multiline who", "who", "First\nSecond", "single-line"),
            ("nonboolean verified", "verified", "true", "boolean"),
            ("nonboolean start", "start_here", "false", "boolean"),
            ("nonboolean ours", "ours", "true", "ours must be a boolean"),
            ("ours as a starter", "ours", True, "kept out of start_here"),
            ("unknown control", "controls", ["blind"], "controls"),
            ("stated absence as a control", "controls", ["no_placebo"], "controls"),
            ("empty controls", "controls", [], "controls"),
            ("repeated control", "controls", ["prompt", "prompt"], "controls cannot repeat"),
            ("scalar control", "controls", "prompt", "controls"),
            ("free-text pointer", "in_this_repo", "see the code", "in_this_repo"),
            ("empty pointer", "in_this_repo", [], "in_this_repo"),
            ("malformed component name", "in_this_repo", ["Steer Add"], "in_this_repo"),
            ("repeated component", "in_this_repo", ["head.scale", "head.scale"], "in_this_repo cannot repeat"),
            ("unregistered component", "in_this_repo", ["steer.no_such_tool"], "not built in"),
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "broken.yaml"
            for name, key, value, expected in cases:
                with self.subTest(name=name):
                    rows = copy.deepcopy(self.rows)
                    rows[0][key] = value
                    path.write_text(dump(rows))
                    result = self.command("lint.py", path)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(expected, result.stderr)
            for name, mutate, expected in [
                ("missing field", lambda rows: rows[0].pop("title"), "missing keys"),
                ("missing pointer", lambda rows: rows[0].pop("in_this_repo"), "missing keys"),
                ("missing subsection", lambda rows: rows[0].pop("subsection"), "subsection"),
                ("duplicate id", lambda rows: rows.append(copy.deepcopy(rows[0])), "duplicate id"),
                ("nine starters", lambda rows: [row.update(start_here=True) for row in rows[:9]], "at most eight"),
                ("wrong subsection parent", lambda rows: rows[0].update(section="evaluation"), "subsection"),
            ]:
                with self.subTest(name=name):
                    rows = copy.deepcopy(self.rows)
                    mutate(rows)
                    path.write_text(dump(rows))
                    result = self.command("lint.py", path)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(expected, result.stderr)

    def test_strict_parser_rejects_unsupported_yaml(self):
        for text in [
            "- id: plain\n", "- id: 'single quoted'\n", "# comment\n",
            "- id: &anchor \"id\"\n", "- id: *anchor\n", "- title: |\n  folded\n",
            "- edit_site: [\"weights\"]\n", "- links: {paper: \"https://example.org\"}\n",
            "- id: \"x\"\n  id: \"y\"\n", "- id: \"x\"\n\ttitle: \"y\"\n",
            "- links:\n    paper: \"https://a.org\"\n    paper: \"https://b.org\"\n",
            "- id: \"x\" # comment\n", "- id: \"x\"\n   title: \"y\"\n",
            "- id: \"x\"\n    orphan: \"y\"\n", "- title: !!str \"x\"\n",
        ]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_yaml(text)
        self.assertTrue(validate(parse_yaml("")))
        self.assertTrue(validate({}))
        self.assertTrue(validate([None]))

    def test_boundary_values_pass(self):
        for date in ("2024", "2024-02", "2024-02-29"):
            rows = copy.deepcopy(self.rows)
            rows[0].update(date=date, links={}, note=" ".join(["word"] * 30) + ".",
                           judged_by=" ".join(["word"] * 12))
            self.assertEqual(validate(parse_yaml(dump(rows))), [])

    def test_render_order_and_unverified_placement(self):
        rows = copy.deepcopy(self.rows[:3])
        for row, date, verified in zip(rows, ("2024", "2026-11", "2026-11-03"), (True, False, True)):
            row.update(date=date, verified=verified)
        text = render(rows)
        self.assertLess(text.index('<a id="feature-discovery-agents">'), text.index('<a id="maia">'))
        self.assertLess(text.index('### Not yet verified'), text.index('<a id="find">'))
        self.assertLess(text.index('<a id="find">'), text.index('<a id="tools">'))
        self.assertEqual([r['date'] for r in ordered(rows)], ["2026-11-03", "2026-11", "2024"])

    def test_direction_lists_and_each_work_rendered_once(self):
        text = render(self.rows)
        closing = text.split("## Open directions\n", 1)[1]
        for row in self.rows:
            self.assertEqual(text.count(f'<a id="{row["id"]}">'), 1)
            if row.get("direction"):
                self.assertIn(f'[{row["id"]}](#{row["id"]})', closing)
        for title in DIRECTIONS.values():
            self.assertIn(f"### {title}", closing)

    def test_new_fields_pass_in_every_allowed_form(self):
        rows = copy.deepcopy(self.rows)
        rows[1].update(ours=True, controls=list(CONTROLS), in_this_repo=["head.scale", "grid.route"])
        rows[2].update(ours=False, in_this_repo=NOT_IMPLEMENTED)
        rows[2].pop("controls", None)
        self.assertEqual(validate(parse_yaml(dump(rows))), [])
        self.assertEqual(parse_yaml(dump(rows)), rows)

    def test_every_record_points_into_the_code_or_says_not_implemented(self):
        components = builtin_components()
        self.assertIsNotNone(components, "the framework in src/ must be importable")
        for row in self.rows:
            where = row["in_this_repo"]
            self.assertTrue(where == NOT_IMPLEMENTED or (isinstance(where, list) and where), row["id"])
        self.assertEqual(unknown_components(self.rows, components), [])
        from agentic_model_editing import registry
        registry.builtins()
        for row in self.rows:
            if isinstance(row["in_this_repo"], list):
                for name in row["in_this_repo"]:
                    self.assertIn(name, registry.COMPONENTS, row["id"])

    def test_controls_are_named_by_the_summary_vocabulary(self):
        for row in self.rows:
            controls = row.get("controls", [])
            self.assertEqual(controls, [c for c in CONTROLS if c in controls], row["id"])
            if "controls" in row:
                self.assertTrue(controls, row["id"])

    def test_own_records_are_marked_and_kept_out_of_start_here(self):
        ours = [row for row in self.rows if row.get("ours")]
        self.assertGreaterEqual(len(ours), 5)
        text = render(self.rows)
        start = text.split("## Start here\n", 1)[1].split("<a id=", 1)[0]
        for row in ours:
            self.assertFalse(row["start_here"], row["id"])
            self.assertEqual(row["venue"], "this repository", row["id"])
            self.assertTrue(row["verified"], row["id"])
            self.assertNotIn(f'(#{row["id"]})', start)
            entry = text.split(f'<a id="{row["id"]}"></a>', 1)[1].split("<a id=", 1)[0]
            self.assertIn(OURS_MARK, entry)
        self.assertEqual(text.count(OURS_MARK), len(ours) + 1)  # each entry, and the sentence that explains it

    def test_every_entry_names_its_cell_and_its_code(self):
        text = render(self.rows)
        page = (ROOT.parent / "space" / "map.md").read_text()
        methods = (ROOT.parent / "space" / "methods_in_code.md").read_text()
        anchors = set(re.findall(r'<a id="(cell-[a-z]+-[a-z]+)"></a>', page))
        for row in self.rows:
            site, chooser = cell(row)
            self.assertIn(site, SITE_ORDER)
            self.assertIn(chooser, CHOOSER_ORDER)
            entry = text.split(f'<a id="{row["id"]}"></a>', 1)[1].split("<a id=", 1)[0]
            self.assertIn(f"(../space/map.md#{cell_anchor(site, chooser)})", entry, row["id"])
            self.assertIn("in this repository: ", entry, row["id"])
            if isinstance(row["in_this_repo"], list):
                for name in row["in_this_repo"]:
                    target = f'builtin-{name.replace(".", "-")}'
                    self.assertIn(f"(../space/methods_in_code.md#{target})", entry, row["id"])
                    self.assertIn(f'<a id="{target}"></a>', methods, row["id"])
            else:
                self.assertIn(f"in this repository: {NOT_IMPLEMENTED}", entry, row["id"])
            self.assertIn(cell_anchor(site, chooser), anchors, row["id"])
            self.assertIn(f'(../related_work/README.md#{row["id"]})', page, row["id"])
        linked = set(re.findall(r"\(\.\./space/map\.md#([^)]+)\)", text))
        self.assertTrue(linked)
        self.assertLessEqual(linked, anchors)
        self.assertEqual(len(anchors), len({cell(row) for row in self.rows}))

    def test_map_is_drawn_from_the_records_and_up_to_date(self):
        from related_work import render_map
        grid = render_map.cells(self.rows)
        self.assertEqual(sum(len(members) for members in grid.values()), len(self.rows))
        self.assertEqual(len(grid), len(SITE_ORDER) * len(CHOOSER_ORDER))
        for name in ("space_map.png", "space_map.svg"):
            self.assertTrue((ROOT.parent / "assets" / "map" / name).is_file(), name)
        png = (ROOT.parent / "assets" / "map" / "space_map.png").read_bytes()
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(int.from_bytes(png[16:20], "big"), 1700, "the map is 1,700 px wide")
        self.assertLess(len(png), 300_000)
        result = self.command("render_map.py", "--check")
        if result.returncode in (3, 4):
            self.skipTest("the map cannot be redrawn here: " + result.stderr.strip())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("OK: the map is up to date", result.stdout)
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            for folder in (first, second):
                self.assertEqual(self.command("render_map.py", "--out", folder).returncode, 0)
            for name in ("space_map.png", "space_map.svg"):
                self.assertEqual((Path(first) / name).read_bytes(), (Path(second) / name).read_bytes(), name)

    def test_urls_are_well_formed(self):
        # The seed check (every URL appears in the source notes) ran once at seeding time;
        # entries are now also filled from the works' own pages.
        for row in self.rows:
            for kind, url in row["links"].items():
                self.assertRegex(url, r"^https://[^\s<>\"]+\.[^\s<>\"]+$", row["id"])
                self.assertNotIn("example.", url, row["id"])


if __name__ == "__main__":
    unittest.main()
