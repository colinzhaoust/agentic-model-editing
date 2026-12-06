"""The pages in space/: the map page, the glossary, methods in code and open questions."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from related_work.catalog import builtin_components, load

ROOT = Path(__file__).resolve().parents[2]
SPACE = ROOT / "space"
SRC = ROOT / "src"
PAGES = ("map.md", "glossary.md", "methods_in_code.md", "open_questions.md")

# The fixed list of project terms: every one must have a glossary entry of at most three sentences.
PROJECT_TERMS = (
    "agent", "arm", "backend", "best prompt", "case", "checker", "claim", "commit", "component", "config",
    "confirm split", "confirmed, exploratory, negative", "controller", "dev split", "dose", "edit", "edit site",
    "edit stack", "elicitor", "fine-tuned reference", "fingerprint", "four-case score", "gap recovered", "grader",
    "group", "identity", "manifest", "mode control", "paired interval", "pass", "pass budget", "placebo", "plugin", "policy",
    "practice split", "probe", "problem", "read-out", "referee", "reply prefix", "result record", "resume", "route",
    "script", "sealed", "seed", "session", "steering", "subject", "test time", "tool", "toy backend",
    "trajectory", "transform", "trial", "unedited model", "version",
    # Words a newcomer meets on the front page and in the docs (glossary gaps found 2026-12-03).
    "credit", "metric", "activation", "attention head", "layer", "vector", "logit", "hook", "chat template", "bf16",
    "token", "neuron", "model card", "model merging",
)
# The terms that people get wrong: each needs a worked example with a command and its printed output.
WORKED = ("placebo", "best prompt", "pass", "gap recovered", "read-out", "mode control", "confirm split", "claim")
OPEN_DIRECTIONS = ("built-to-be-editable", "neurons-as-edit-sites", "agents-that-merge", "formats-beyond-chat",
                   "controllers-that-can-say-no-edit", "agent-against-script-on-equal-footing")


def slug(heading):
    """The anchor GitHub gives a heading."""
    text = re.sub(r"[`*_]", "", heading.strip().lower())
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return re.sub(r"[^\w\- ]", "", text).replace(" ", "-")


def anchors(path):
    text = path.read_text(encoding="utf-8")
    found = set(re.findall(r'<a id="([^"]+)"', text))
    in_code = False
    for line in text.splitlines():
        if line.startswith("```"):
            in_code = not in_code
        elif not in_code and re.match(r"#{1,6} ", line):
            found.add(slug(line.lstrip("#")))
    return found


def prose(text):
    """A page without its code blocks and code spans, for link and wording checks."""
    return re.sub(r"`[^`\n]*`", "", re.sub(r"```.*?```", "", text, flags=re.S))


def entries(text):
    """Glossary entries: term -> the text under its heading."""
    parts = re.split(r"^### (.+)$", text.split("\n## The commands", 1)[0], flags=re.M)
    return {parts[i].strip(): parts[i + 1] for i in range(1, len(parts), 2)}


def console_steps(block):
    """Split a console block into (command, expected output) pairs; a here-document stays with its command."""
    steps, lines, i = [], block.splitlines(), 0
    while i < len(lines):
        if not lines[i].startswith("$ "):
            raise ValueError(f"output before a command: {lines[i]!r}")
        command = [lines[i][2:]]
        i += 1
        if "<<'EOF'" in command[0]:
            while lines[i] != "EOF":
                command.append(lines[i])
                i += 1
            command.append(lines[i])
            i += 1
        expected = []
        while i < len(lines) and not lines[i].startswith("$ "):
            expected.append(lines[i])
            i += 1
        steps.append(("\n".join(command), "\n".join(expected)))
    return steps


class SpaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = load()
        cls.components = builtin_components()
        cls.text = {name: (SPACE / name).read_text(encoding="utf-8") for name in PAGES}

    def script(self, name, *args):
        return subprocess.run([sys.executable, str(SPACE / name), *args], capture_output=True, text=True, cwd=ROOT,
                              env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))

    def environment(self):
        return dict(os.environ, PYTHONPATH=os.pathsep.join([str(SRC), str(ROOT)]), PYTHONDONTWRITEBYTECODE="1",
                    PYTHONIOENCODING="utf-8", AME_TEST_PYTHON=sys.executable)

    # ------------------------------------------------------------------ generated pages
    def test_generated_pages_are_up_to_date(self):
        for name in ("render_map_page.py", "render_methods.py"):
            result = self.script(name, "--check")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_a_stale_page_fails_the_check_without_being_written(self):
        with tempfile.TemporaryDirectory() as directory:
            for name in ("render_map_page.py", "render_methods.py"):
                path = Path(directory) / (name + ".md")
                path.write_text("stale\n")
                self.assertNotEqual(self.script(name, "--check", "--output", str(path)).returncode, 0)
                self.assertEqual(path.read_text(), "stale\n")

    # ------------------------------------------------------------------ the map page
    def test_every_label_on_the_map_is_a_heading_of_the_map_page(self):
        from related_work import render_map
        headings = {line.lstrip("#").strip() for line in self.text["map.md"].splitlines()
                    if re.match(r"#{2,4} ", line)}
        for label in render_map.labels():
            self.assertIn(label, headings)

    def test_map_page_shows_the_picture_with_alt_text_and_a_caption(self):
        page = self.text["map.md"]
        image = re.search(r'<img src="([^"]+space_map\.png)" alt="([^"]+)" width="850">', page)
        self.assertTrue(image)
        self.assertTrue((SPACE / image.group(1)).is_file())
        self.assertGreaterEqual(len(image.group(2).split()), 30)
        caption = page.split(image.group(0), 1)[1].strip().split("\n", 1)[0]
        self.assertTrue(caption.startswith("*The map."))
        self.assertIn('"not stated in our summary", not "not done"', caption)
        self.assertIn(f"Of {len(self.rows)} listed works", caption)

    def test_the_three_tags_sketch_comes_before_the_map_with_its_alt_text_and_caption(self):
        from space import render_map_page
        page = self.text["map.md"]
        file, alt, caption = render_map_page.sketch_entry(render_map_page.SKETCH)
        sketch = page.index(f'<img src="../{file}"')
        self.assertLess(sketch, page.index("space_map.png"))
        self.assertIn(alt.replace('"', "&quot;"), page)
        self.assertIn(f"*{caption}*", page)

    def test_the_shape_of_the_field_is_counted_from_the_list_near_the_top(self):
        from related_work.render_map import REFEREE_THREE, level
        page = self.text["map.md"]
        section = page.split("## The shape of the field, in counts", 1)[1].split("\n## ", 1)[0]
        self.assertLess(page.index("## The shape of the field"), page.index("## How to place a work"))
        total = len(self.rows)
        na = sum(row["chosen_by"] == "na" for row in self.rows)
        agent = sum(row["chosen_by"] == "agent" for row in self.rows)
        self.assertIn(f"{na} of the {total} works", section)
        self.assertIn(f"an agent in {agent}", section)
        for control in REFEREE_THREE:
            self.assertIn(f" in {sum(control in row.get('controls', ()) for row in self.rows)}", section)
        full = sum(level(row) == "full" for row in self.rows)
        self.assertRegex(section, rf"\b{full} of the {total} names? all three")
        self.assertIn("lower bound", section)

    def test_map_page_lists_every_open_question_with_a_link(self):
        page = self.text["map.md"]
        section = page.split("\n## Open questions\n", 1)[1].split("\n## ", 1)[0]
        for anchor in OPEN_DIRECTIONS:
            self.assertEqual(section.count(f"](open_questions.md#{anchor})"), 1, anchor)
        self.assertEqual(len([line for line in section.splitlines() if line.startswith("- ")]), len(OPEN_DIRECTIONS))

    def test_every_builtin_has_exactly_one_place(self):
        from space import render_map_page
        table = self.text["map.md"].split("## Where this repository's built-ins sit", 1)[1].split("\n## ", 1)[0]
        rows = [line for line in table.splitlines() if line.startswith("| ") and "`" in line.split("|")[1]]
        self.assertEqual(len(rows), len(self.components))
        for name, card in self.components.items():
            kind, where = render_map_page.builtin_place(name, card)
            self.assertIn(kind, ("column", "row", "role"))
            self.assertEqual(sum(f"`{name}`" in row.split("|")[1] for row in rows), 1, name)

    def test_every_axis_value_has_a_short_definition_and_an_example_in_its_own_cell(self):
        from space import render_map_page
        by_id = {row["id"]: row for row in self.rows}
        for site, (text, example) in render_map_page.SITES.items():
            self.assertLessEqual(len(re.split(r"(?<=[.!?])\s+", text.strip())), 3, site)
            self.assertEqual(by_id[example]["edit_site"][0], site)
        for chooser, (text, example) in render_map_page.CHOOSERS.items():
            self.assertLessEqual(len(re.split(r"(?<=[.!?])\s+", text.strip())), 3, chooser)
            self.assertEqual(by_id[example]["chosen_by"], chooser)

    def test_where_to_start_has_three_paths_with_code_a_doc_page_and_two_works(self):
        from space import render_map_page
        self.assertEqual(len(render_map_page.PATHS), 3)
        ids = {row["id"] for row in self.rows}
        for want, names, doc, works, _ in render_map_page.PATHS:
            self.assertIn(f"### {want}", self.text["map.md"])
            self.assertTrue(set(names) <= set(self.components), want)
            self.assertTrue((SPACE / doc).is_file() and "/docs/" in doc, want)
            self.assertEqual(len(works), 2)
            self.assertTrue(set(works) <= ids, want)

    # ------------------------------------------------------------------ the glossary
    def test_every_project_term_has_an_entry_of_at_most_three_sentences_linked_to_code_or_docs(self):
        found = entries(self.text["glossary.md"])
        self.assertEqual(sorted(found), sorted(PROJECT_TERMS))
        self.assertEqual(list(found), sorted(found, key=str.lower), "entries are in alphabetical order")
        for term, body in found.items():
            definition, _, rest = body.strip().partition("\nWhere:")
            self.assertTrue(rest, f"{term}: no 'Where:' line")
            sentences = [s for s in re.split(r"(?<=[.!?])\s+", prose(definition).strip()) if s]
            self.assertTrue(1 <= len(sentences) <= 3, f"{term}: {len(sentences)} sentences")
            where = rest.split("\n", 1)[0]
            self.assertTrue(re.search(r"\]\(\.\./(src|docs|examples|related_work)/|\]\(\.\./(README|FINDINGS)\.md|\]\(map\.md",
                                      where), term)
            self.assertIn(f"](#{slug(term)})", self.text["glossary.md"], term)

    def test_the_terms_people_get_wrong_have_a_worked_example_with_output(self):
        found = entries(self.text["glossary.md"])
        with_example = {term for term, body in found.items() if "**Worked example" in body}
        self.assertEqual(with_example, set(WORKED))
        for term in WORKED:
            block = re.search(r"```console\n(.*?)```", found[term], re.S)
            self.assertTrue(block, term)
            self.assertTrue(any(output for _, output in console_steps(block.group(1))), term)

    def test_every_command_of_the_cli_is_in_the_glossary(self):
        sys.path.insert(0, str(SRC))
        from agentic_model_editing.cli import parser
        choices = next(action.choices for action in parser()._actions if getattr(action, "choices", None))
        table = self.text["glossary.md"].split("## The commands", 1)[1]
        for command in choices:
            self.assertIn(f"| `ame {command}", table, command)

    # ------------------------------------------------------------------ methods in code
    def test_methods_page_lists_every_pointer_every_builtin_and_the_count_of_the_rest(self):
        from related_work.catalog import NOT_IMPLEMENTED
        page = self.text["methods_in_code.md"]
        first = page.split("## Listed works with components here", 1)[1].split("\n## ", 1)[0]
        rest = page.split("## The works that are not implemented here", 1)[1]
        implemented = [row for row in self.rows if row["in_this_repo"] != NOT_IMPLEMENTED]
        for row in self.rows:
            link = f"(../related_work/README.md#{row['id']})"
            if row in implemented:
                self.assertEqual(first.count(link), 1, row["id"])
                for name in row["in_this_repo"]:
                    self.assertIn(f"`{name}`", first.split(link, 1)[1].split("\n", 1)[0])
            else:
                self.assertEqual(rest.count(link), 1, row["id"])
        for name in self.components:
            self.assertEqual(page.count(f'<a id="builtin-{name.replace(".", "-")}"></a>'), 1, name)
        self.assertIn(f"| **All** | {len(self.rows)} | {len(implemented)} | {len(self.rows) - len(implemented)} |",
                      page)

    def test_every_recipe_on_the_methods_page_runs_on_the_toy_backend(self):
        from space import render_methods
        for recipe in render_methods.RECIPES:
            with self.subTest(recipe=recipe["key"]), tempfile.TemporaryDirectory() as directory:
                if recipe["language"] == "python":
                    command = [sys.executable, "-c", recipe["code"]]
                else:
                    command = ["bash", "-c", SHELL_PREAMBLE + recipe["code"]]
                    if not shutil.which("bash"):
                        self.skipTest("console recipes need bash")
                cwd = ROOT if "examples." in recipe["code"] else directory
                result = subprocess.run(command, cwd=cwd, env=self.environment(), capture_output=True, text=True,
                                        timeout=120)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    # ------------------------------------------------------------------ open questions
    def test_each_open_direction_names_works_a_gap_code_and_a_first_experiment(self):
        page = self.text["open_questions.md"]
        ids = {row["id"] for row in self.rows}
        sections = re.split(r'<a id="([a-z\-]+)"></a>', page)
        found = {sections[i]: sections[i + 1] for i in range(1, len(sections), 2)}
        self.assertEqual(tuple(found), OPEN_DIRECTIONS)
        for anchor, body in found.items():
            for part in ("**The question.**", "**What exists.**", "**The gap.**", "**Start from.**",
                         "**First experiment"):
                self.assertIn(part, body, anchor)
            works = re.findall(r"\(\.\./related_work/README\.md#([a-z0-9\-]+)\)", body)
            self.assertGreaterEqual(len(works), 2, anchor)
            self.assertTrue(set(works) <= ids, anchor)
            start = body.split("**Start from.**", 1)[1].split("**First experiment", 1)[0]
            self.assertTrue(any(f"`{name}`" in start for name in self.components), anchor)
            self.assertIn("](../docs/", start, anchor)
            self.assertTrue(re.search(r"```(console|python)\n", body.split("**First experiment", 1)[1]), anchor)

    # ------------------------------------------------------------------ all four pages
    def test_every_link_target_exists(self):
        for name in PAGES:
            for label, target in re.findall(r"\[([^\]]*)\]\(([^)\s]+)\)", prose(self.text[name])):
                if re.match(r"https?://", target):
                    continue
                path, _, anchor = target.partition("#")
                file = (SPACE / path) if path else SPACE / name
                self.assertTrue(file.exists(), f"{name}: {target}")
                if anchor and file.suffix == ".md":
                    self.assertIn(anchor, anchors(file), f"{name}: {target}")
            for target in re.findall(r'<img src="([^"]+)"', self.text[name]):
                self.assertTrue((SPACE / target).is_file(), f"{name}: {target}")

    def test_no_machine_or_person_leaks_into_the_generated_files(self):
        files = [SPACE / name for name in PAGES] + [ROOT / "related_work" / "README.md",
                                                     ROOT / "related_work" / "papers.yaml",
                                                     ROOT / "assets" / "map" / "space_map.svg"]
        for path in files:
            text = path.read_text(encoding="utf-8")
            for needle in ("/Users/", "/home/", str(Path.home())):
                self.assertNotIn(needle, text, path.name)
            if path.suffix == ".md":
                self.assertFalse(re.search(r"\bAME\b", prose(text)), f"{path.name}: bare acronym in prose")

    def test_console_examples_print_what_the_pages_say(self):
        if not shutil.which("bash"):
            self.skipTest("the worked examples are shell commands")
        for name in ("glossary.md", "open_questions.md"):
            with self.subTest(page=name), tempfile.TemporaryDirectory() as directory:
                for block in re.findall(r"```console\n(.*?)```", self.text[name], re.S):
                    for command, expected in console_steps(block):
                        result = subprocess.run(["bash", "-c", SHELL_PREAMBLE + command + "\n"], cwd=directory,
                                                env=self.environment(), capture_output=True, text=True, timeout=120)
                        self.assertEqual(result.returncode, 0, f"{name}: {command}\n{result.stderr}")
                        self.assertEqual(result.stdout.rstrip("\n"), expected.rstrip("\n"), f"{name}: {command}")

    def test_python_sketches_marked_tested_run_and_print_what_follows(self):
        page = self.text["open_questions.md"]
        blocks = re.findall(r"```python\n(# tested\n.*?)```\n\n```text\n(.*?)```", page, re.S)
        self.assertTrue(blocks)
        for code, expected in blocks:
            with tempfile.TemporaryDirectory() as directory:
                result = subprocess.run([sys.executable, "-c", code], cwd=directory, env=self.environment(),
                                        capture_output=True, text=True, timeout=120)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), expected.strip())


# `ame` and `python` as the pages write them, without an installed package.
SHELL_PREAMBLE = 'ame() { "$AME_TEST_PYTHON" -m agentic_model_editing "$@"; }\npython() { "$AME_TEST_PYTHON" "$@"; }\n'


if __name__ == "__main__":
    unittest.main()
