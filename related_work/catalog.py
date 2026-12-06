"""Shared schema and strict, dependency-free reader for the catalog's YAML subset.

Only a block sequence of records is accepted. Scalars are JSON double-quoted
strings or lowercase booleans; links are a block mapping (or {}); edit_site,
controls and in_this_repo are block sequences (in_this_repo may instead be the
one string "not implemented here"). Comments, aliases, tags, folded scalars,
and other YAML forms are deliberately rejected instead of being silently
misinterpreted.

The same module holds the rule that places a record on the map of the space
(`cell`), so the list, the map image and the map page cannot disagree.
"""

import datetime
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
SECTIONS = {
    "controllers": "Agents that interpret or edit models",
    "tools": "The edit and tool space",
    "readouts": "Read-outs and controllers inside the model",
    "merging": "Model merging and souping",
    "evaluation": "Evaluation discipline",
    "cautionary": "Negative and cautionary results",
}
SUBSECTIONS = {
    "controllers": {
        "interp-agents": "Interpretability agents",
        "auditing-agents": "Auditing and debugging agents",
        "steer-edit-agents": "Agents that steer or edit",
        "weight-space-programming": "Weight-space programming and self-editing",
        "benchmarks": "Benchmarks for interpretability agents",
    },
    "tools": {
        "steering": "Activation steering",
        "feature-neuron-tools": "Feature and neuron tools",
        "attention-decoding": "Attention and decoding",
        "depth": "Depth adaptation",
        "knowledge-editing": "Knowledge editing",
        "adaptation": "Adaptation and editable models",
        "toolkits": "Toolkits",
    },
}
DIRECTIONS = {
    "native-interpretability": "Native interpretability",
    "neuron-level": "Neuron-level interpretability",
    "agentic-souping": "Agentic model souping",
}
SITES = {"weights", "activations", "attention", "decoding", "prompt", "merge", "training", "none"}
CHOOSERS = {"agent", "scripted", "human", "training", "na"}
# Comparisons that a record's judged_by text names. A lower bound read from a
# 14-word summary: a value is listed only when the text names it, and a missing
# value means "not stated in our summary", never "not done".
CONTROLS = ("unedited", "prompt", "placebo", "finetune", "human", "held_out")
NOT_IMPLEMENTED = "not implemented here"
REQUIRED = {
    "id", "title", "who", "date", "venue", "links", "section", "edit_site",
    "chosen_by", "judged_by", "note", "verified", "start_here", "in_this_repo",
}
OPTIONAL = {"subsection", "direction", "ours", "controls"}
SEQUENCES = ("edit_site", "controls", "in_this_repo")
COMPONENT_NAME = r"[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)*"

# The map of the space. Columns are edit_site values, rows are chosen_by values,
# in the order drawn; the labels are the words used on the map and its page.
SITE_ORDER = ("none", "prompt", "activations", "attention", "decoding", "weights", "merge", "training")
SITE_LABELS = {
    "none": "read only", "prompt": "prompt", "activations": "activations",
    "attention": "attention", "decoding": "decoding", "weights": "weights",
    "merge": "merge", "training": "trained in",
}
CHOOSER_ORDER = ("human", "agent", "scripted", "na", "training")
CHOOSER_LABELS = {
    "human": "a human", "agent": "an agent", "scripted": "a script",
    "na": "the shelf", "training": "training",
}
MAP_PAGE = "../space/map.md"


def cell(row):
    """Place a record on the map from its tags alone: (first listed edit_site, chosen_by)."""
    return row["edit_site"][0], row["chosen_by"]


def cell_anchor(site, chooser):
    return f"cell-{site}-{chooser}"


def cell_label(site, chooser):
    return f"{SITE_LABELS[site]} × {CHOOSER_LABELS[chooser]}"


def parse_yaml(text):
    """Parse exactly the documented subset, rejecting duplicate keys as well."""
    records = []
    record = None
    container = None

    def fail(number, message):
        raise ValueError(f"YAML line {number}: {message}")

    def scalar(value, number):
        if value in ("true", "false"):
            return value == "true"
        if not value.startswith('"'):
            fail(number, "expected a double-quoted string or true/false")
        try:
            result = json.loads(value)
        except (ValueError, TypeError) as exc:
            fail(number, f"invalid quoted string: {exc}")
        if not isinstance(result, str):
            fail(number, "expected a string")
        return result

    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        if "\t" in line or line.rstrip() != line:
            fail(number, "tabs and trailing whitespace are unsupported")
        if line.startswith("- "):
            record = {}
            records.append(record)
            container = None
            body = line[2:]
        elif line.startswith("    "):
            if record is None or container is None:
                fail(number, "unexpected nested value")
            body = line[4:]
            if container in SEQUENCES:
                if not body.startswith("- "):
                    fail(number, "expected a block sequence item")
                record[container].append(scalar(body[2:], number))
            else:
                match = re.fullmatch(r"([a-z_]+): (.+)", body)
                if not match:
                    fail(number, "expected a links mapping item")
                key, value = match.groups()
                if key in record[container]:
                    fail(number, f"duplicate links key {key}")
                record[container][key] = scalar(value, number)
            continue
        elif line.startswith("  ") and record is not None:
            body = line[2:]
        else:
            fail(number, "expected a record or two-space record field")
        match = re.fullmatch(r"([a-z_]+):(?: (.+))?", body)
        if not match:
            fail(number, "invalid field syntax")
        key, value = match.groups()
        if key in record:
            fail(number, f"duplicate record key {key}")
        container = None
        if key in ("links",) + SEQUENCES and value is None:
            record[key] = {} if key == "links" else []
            container = key
        elif key == "links" and value == "{}":
            record[key] = {}
        elif value is None:
            fail(number, "only links, edit_site, controls and in_this_repo may contain nested values")
        else:
            record[key] = scalar(value, number)
    return records


def valid_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}(?:-\d{2}(?:-\d{2})?)?", value):
        return False
    parts = [int(part) for part in value.split("-")]
    try:
        datetime.date(*(parts + [1] * (3 - len(parts))))
    except ValueError:
        return False
    return True


def valid_url(value):
    if not isinstance(value, str) or re.search(r'[\s<>"\\]', value):
        return False
    if re.search(r"%(?![0-9a-fA-F]{2})", value):
        return False
    try:
        url = urlsplit(value)
        host = url.hostname
        port = url.port
        return bool(url.scheme in ("https", "http") and host
                    and not url.username and not url.password
                    and (port is None or 0 < port < 65536)
                    and re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?", host)
                    and all(label and len(label) <= 63 and not label.startswith("-")
                            and not label.endswith("-") for label in host.split(".")))
    except ValueError:
        return False


def validate(records):
    """Return all schema errors without crashing on malformed input types."""
    errors = []
    if not isinstance(records, list) or not records:
        return ["catalog must be a nonempty list of records"]
    seen = set()
    starters = 0
    for index, row in enumerate(records, 1):
        prefix = f"record {index}"
        if not isinstance(row, dict):
            errors.append(f"{prefix}: expected a mapping")
            continue
        def error(message):
            errors.append(f"{prefix}: {message}")
        missing = REQUIRED - row.keys()
        unknown = row.keys() - REQUIRED - OPTIONAL
        if missing:
            error(f"missing keys: {', '.join(sorted(missing))}")
        if unknown:
            error(f"unknown keys: {', '.join(sorted(map(str, unknown)))}")
        for key in (REQUIRED | OPTIONAL) - {"links", "verified", "start_here", "ours"} - set(SEQUENCES):
            if key in row and (not isinstance(row[key], str) or not row[key].strip()
                               or any(ord(c) < 32 for c in row[key])):
                error(f"{key} must be a nonempty single-line string")
        slug = row.get("id")
        if not isinstance(slug, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            error("id must be a lowercase slug")
        elif slug in seen:
            error(f"duplicate id: {slug}")
        else:
            seen.add(slug)
        if not valid_date(row.get("date")):
            error("date must be a real YYYY, YYYY-MM, or YYYY-MM-DD date")
        section = row.get("section")
        if not isinstance(section, str) or section not in SECTIONS:
            error("invalid section")
        elif section in SUBSECTIONS:
            sub = row.get("subsection")
            if not isinstance(sub, str) or sub not in SUBSECTIONS[section]:
                error("invalid or missing subsection")
        elif "subsection" in row:
            error("subsection is only allowed for controllers and tools")
        for key, choices in (("chosen_by", CHOOSERS), ("direction", DIRECTIONS)):
            if key in row and (not isinstance(row[key], str) or row[key] not in choices):
                error(f"invalid {key}")
        sites = row.get("edit_site")
        if (not isinstance(sites, list) or not sites
                or any(not isinstance(site, str) or site not in SITES for site in sites)):
            error("edit_site must be a nonempty list of valid sites")
        elif len(set(sites)) != len(sites) or ("none" in sites and len(sites) != 1):
            error("edit_site cannot repeat sites or combine none with another site")
        links = row.get("links")
        if not isinstance(links, dict):
            error("links must be a mapping")
        else:
            for key, value in links.items():
                if key not in {"paper", "code", "page"}:
                    error(f"unknown links key: {key}")
                if not valid_url(value):
                    error(f"invalid URL for links.{key}")
        for key in ("verified", "start_here"):
            if type(row.get(key)) is not bool:
                error(f"{key} must be a boolean")
        starters += row.get("start_here") is True
        if "ours" in row and type(row["ours"]) is not bool:
            error("ours must be a boolean")
        if row.get("ours") is True and row.get("start_here") is True:
            error("ours records are kept out of start_here")
        if "controls" in row:
            controls = row["controls"]
            if (not isinstance(controls, list) or not controls
                    or any(not isinstance(c, str) or c not in CONTROLS for c in controls)):
                error("controls must be a nonempty list drawn from " + ", ".join(CONTROLS)
                      + "; leave the field out when the summary names none")
            elif len(set(controls)) != len(controls):
                error("controls cannot repeat a value")
        if "in_this_repo" in row:
            where = row["in_this_repo"]
            if isinstance(where, str):
                if where != NOT_IMPLEMENTED:
                    error(f'in_this_repo must be a list of component names or "{NOT_IMPLEMENTED}"')
            elif (not isinstance(where, list) or not where
                  or any(not isinstance(n, str) or not re.fullmatch(COMPONENT_NAME, n) for n in where)):
                error(f'in_this_repo must be a list of component names or "{NOT_IMPLEMENTED}"')
            elif len(set(where)) != len(where):
                error("in_this_repo cannot repeat a component")
        note = row.get("note")
        if isinstance(note, str):
            if len(note.split()) > 30:
                error("note exceeds 30 words")
            if not note.endswith("."):
                error("note must end with a period")
            if re.search(r"[.!?]\s+\S", note):
                error("note must be one sentence")
        judged = row.get("judged_by")
        if isinstance(judged, str) and len(judged.split()) > 14:
            error("judged_by exceeds 14 words")
    if starters > 8:
        errors.append("at most eight records may set start_here")
    return errors


def unknown_components(records, registered):
    """Return 'id: name' for every in_this_repo name that is not a registered component."""
    return [f'{row["id"]}: {name}' for row in records if isinstance(row.get("in_this_repo"), list)
            for name in row["in_this_repo"] if name not in registered]


def builtin_components():
    """The framework's built-ins, read from ../src: name -> card. None if the framework is not importable.

    A card has category, version, description, kind, cost, backends, placebo, placebo_note, example,
    `source` / `line` (the file, relative to the repository root, and line that define the component) and
    `page` (its page under docs/builtins/, or None).
    """
    import sys
    source = str(ROOT.parent / "src")
    sys.dont_write_bytecode = True
    if source not in sys.path:
        sys.path.insert(0, source)
    try:
        from agentic_model_editing import registry
        registry.builtins()
    except Exception:
        return None
    package = Path(registry.__file__).resolve().parent
    cards = {}
    for name, component in registry.COMPONENTS.items():
        card = component.describe()
        path, line = card.pop("defined_at").rsplit(":", 1)
        path = Path(path).resolve()
        if package not in path.parents:
            continue
        page = ROOT.parent / "docs" / "builtins" / f"{name}.md"
        card.update(example=component.example, line=int(line),
                    source=path.relative_to(ROOT.parent.resolve()).as_posix(),
                    page=f"docs/builtins/{name}.md" if page.is_file() else None)
        cards[name] = card
    return cards


def load(path=ROOT / "papers.yaml"):
    records = parse_yaml(Path(path).read_text(encoding="utf-8"))
    errors = validate(records)
    if errors:
        raise ValueError("\n".join(errors))
    return records
