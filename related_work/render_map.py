"""Draw the map of the space from papers.yaml (assets/map/space_map.png and .svg).

    python3 related_work/render_map.py            draw both files
    python3 related_work/render_map.py --check    re-draw into a temporary folder, compare with the committed files
                                                  (exit 0 up to date, 1 stale, 3 drawn with other library
                                                  versions, 4 matplotlib or Pillow not installed)
    python3 related_work/render_map.py --measure  print the cell counts, the smallest text and the layout warnings
    python3 related_work/render_map.py --out DIR  write the files to DIR (for a look before committing)

Paths are taken from the place of this file, so it runs from any folder. Needs matplotlib, nothing else.

The map is a grid. Columns are the list's `edit_site` values (where the edit acts), rows are its `chosen_by`
values (who chose it). A record is placed from its tags alone by `catalog.cell`: its first listed edit site and
its chooser. Nothing in the picture is typed by hand except the names of the axes and of the regions, which are
the constants below; the map page (space/map.md) is written from the same constants, so the words agree.

One mark is one record. A circle is somebody else's work, a star is this repository's. The fill says how many of
the referee's three comparisons (unedited model, best prompt, placebo) the record's `controls` field names: open
for none, half for one or two, full for all three. `controls` is a lower bound read from a 14-word summary, so an
open mark means "not stated in our summary", never "not done".

Style: a clean figure, not a sketch, because it places real works. Colours come from assets/palette.py only
(navy ink for all text, blue for this repository's marks and ground, grey for the grid); the two pale fills
are those colours mixed with white. Text stays ink even on the pale blue ground, where blue text would be
3.9 : 1, below the 4.5 : 1 that small text needs.
The file is 1700 px wide and is meant to be shown at width="850"; no text is smaller than 22 px in the file, which
is 11 px there. The font is DejaVu Sans, which matplotlib ships. Nothing is random: the same data and the same
matplotlib give the same bytes on the machine that drew the files. A draw also writes the hashes of its inputs
and files to assets/drawn_record.json, and `--check` reads them first, so a stale map is found on any machine
(assets/drawn_record.py). The SVG keeps its text as text; it is drawn for the same font.
"""
import argparse
import filecmp
import math
import re
import sys
import tempfile
from collections import Counter, namedtuple
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parent
for folder in (HERE, REPO / "assets"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from catalog import (CHOOSER_LABELS, CHOOSER_ORDER, SITE_LABELS, SITE_ORDER,  # noqa: E402
                     cell, cell_anchor, load)
import drawn_record  # noqa: E402
from palette import BLUE, GREY, NAVY  # noqa: E402

OUT = REPO / "assets" / "map"
NAME = "space_map"
FILES = [OUT / f"{NAME}.png", OUT / f"{NAME}.svg"]
# What the picture depends on; the hashes go into the record of a draw (assets/drawn_record.py).
INPUTS = [HERE / "papers.yaml", HERE / "catalog.py", Path(__file__).resolve(), REPO / "assets" / "palette.py"]
# The libraries that drew the committed files. Other versions may place a pixel differently, so `--check`
# compares bytes only under these; update the line when the files are redrawn with newer libraries.
DRAWN_WITH = {"matplotlib": "3.5.1", "PIL": "9.0.1"}
REFEREE_THREE = ("unedited", "prompt", "placebo")

# ---------------------------------------------------------------------------------------------------------
# Regions: named groups of cells. `kind` is "area" (a part of the field, solid outline), "ours" (where this
# repository's tools and controllers act, pale blue ground) or "open" (an open direction, dashed outline).
# A region is the block of cells from (first_site, first_chooser) to (last_site, last_chooser), inclusive.
# ---------------------------------------------------------------------------------------------------------
Region = namedtuple("Region", "name kind first_site last_site first_chooser last_chooser sections")
REGIONS = (
    Region("Model merging", "area", "merge", "merge", "human", "na",
           ("Model merging and souping",)),
    Region("Interpretability and auditing agents", "area", "none", "none", "agent", "agent",
           ("Agents that interpret or edit models",)),
    Region("Agentic model editing with a referee", "ours", "prompt", "decoding", "agent", "scripted",
           ("this repository",)),
    Region("Weight-space programming", "area", "weights", "weights", "agent", "agent",
           ("Weight-space programming and self-editing",)),
    Region("Steering recipes", "area", "activations", "activations", "scripted", "na",
           ("Activation steering", "Feature and neuron tools")),
    Region("Attention and decoding interventions", "area", "attention", "decoding", "scripted", "na",
           ("Attention and decoding",)),
    Region("Knowledge editing", "area", "weights", "weights", "scripted", "scripted",
           ("Knowledge editing",)),
    Region("Read-outs and evaluation", "area", "none", "none", "na", "na",
           ("Read-outs and controllers inside the model", "Evaluation discipline",
            "Negative and cautionary results")),
    Region("Learned controllers and adapters", "area", "none", "training", "training", "training",
           ("Adaptation and editable models",)),
    Region("Open: built to be editable", "open", "training", "training", "human", "na",
           ("Open directions: Native interpretability",)),
    Region("Open: neurons as edit sites", "open", "activations", "activations", "agent", "agent",
           ("Open directions: Neuron-level interpretability",)),
    Region("Open: agents that merge", "open", "merge", "merge", "agent", "agent",
           ("Open directions: Agentic model souping",)),
)
AXIS_LINE = "Columns: where the edit acts.  Rows: who chose the edit."
OURS_SUFFIX = ": this repository"
LEGEND = (
    ("marks", (("none", "o", "none of the three named"), ("left", "o", "one or two named"),
               ("full", "o", "all three named"), ("full", "*", "this repository's work, same rule"))),
    ("text", "One mark is one work, placed at its first listed edit site. The three comparisons are the "
             "unedited model, the best prompt and a placebo. An open mark means our short summary of the "
             "work names none of them; it does not mean none was run."),
    ("lines", (("area", "an area of the field, named in italics at its lower left"),
               ("open", "an open direction"), ("ours", "where this repository's tools act"))),
)

# ---------------------------------------------------------------------------------------------------------
# Canvas, in pixels of the PNG file.
# ---------------------------------------------------------------------------------------------------------
DPI = 100
WIDTH = 1700               # shown at width="850"
MARGIN = 14
LABEL_W = 136              # the column of row names
PAD = 12                   # inside a cell
F_MIN = 22                 # smallest text: 11 px at the displayed width
F_HEAD = 25
F_COUNT = 30
LEAD = 1.24                # line height over font size
MARK_PITCH = 20
MARK_SIZE = 15             # diameter of a circle; a star is drawn larger
MARKS_PER_ROW = 6
COUNT_W = 48               # room kept for the count at the left of the marks
TITLES_PER_CELL = 3
TITLE_LINES = 2
PNG_COLOURS = 64

N_COLS = len(SITE_ORDER)
CELL_W = (WIDTH - 2 * MARGIN - LABEL_W) / N_COLS


def mix(colour, share):
    """A palette colour mixed with white; share is the part of the colour that stays."""
    rgb = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(255 - (255 - v) * share):02x}" for v in rgb)


GRID = mix(GREY, 0.45)
OURS_GROUND = mix(BLUE, 0.10)


# ---------------------------------------------------------------------------------------------------------
# Rules that turn records into what a cell shows.
# ---------------------------------------------------------------------------------------------------------
def short_title(title):
    """A short name by rule: a bracketed name at the end, else the words before a colon, else the title."""
    match = re.search(r"\(([^()]+)\)\s*$", title)
    if match and re.search(r"[A-Z]", match.group(1)) and len(match.group(1)) <= 16:
        head = title[:match.start()].strip()
        if " " not in head and len(head) <= 16:
            return head
        return match.group(1)
    return title.split(":", 1)[0].strip()


def mark_order(rows):
    """Order of the marks in a cell and of its section on the map page: ours, then 'Start here', then oldest."""
    return sorted(rows, key=lambda r: (not r.get("ours", False), not r["start_here"], r["date"], r["id"]))


def shown_titles(rows):
    """Up to three records named in a cell: the earliest of ours, then 'Start here' entries, then the oldest."""
    ordered = mark_order(rows)
    ours = [r for r in ordered if r.get("ours")]
    rest = [r for r in ordered if not r.get("ours")]
    return (ours[:1] + rest)[:TITLES_PER_CELL]


def level(row):
    """How many of the referee's three comparisons the record's controls name: none, left (half) or full."""
    named = sum(c in row.get("controls", ()) for c in REFEREE_THREE)
    return "none" if named == 0 else "full" if named == len(REFEREE_THREE) else "left"


def cells(rows):
    grid = {(s, c): [] for s in SITE_ORDER for c in CHOOSER_ORDER}
    for row in rows:
        grid[cell(row)].append(row)
    return grid


def region_cells(region):
    sites = SITE_ORDER[SITE_ORDER.index(region.first_site):SITE_ORDER.index(region.last_site) + 1]
    choosers = CHOOSER_ORDER[CHOOSER_ORDER.index(region.first_chooser):
                             CHOOSER_ORDER.index(region.last_chooser) + 1]
    return [(s, c) for c in choosers for s in sites]


def labels():
    """Every word on the map that the map page must carry as a heading, word for word."""
    return ([SITE_LABELS[s] for s in SITE_ORDER] + [CHOOSER_LABELS[c] for c in CHOOSER_ORDER]
            + [r.name for r in REGIONS])


# ---------------------------------------------------------------------------------------------------------
# Drawing.
# ---------------------------------------------------------------------------------------------------------
class Canvas:
    """Text measured and drawn in file pixels, with a log for the layout checks."""

    def __init__(self):
        import matplotlib
        matplotlib.use("Agg")
        from matplotlib.backends.backend_agg import RendererAgg
        from matplotlib.font_manager import FontProperties
        self.props = FontProperties
        self.measurer = RendererAgg(WIDTH, 100, DPI)
        self.ops = []          # deferred drawing calls
        self.texts = []        # (x0, y0, x1, y1, string, size) of every piece of text
        self.too_wide = []     # single words wider than the room they were given

    def font(self, size, bold=False, italic=False):
        return self.props(family="DejaVu Sans", size=size * 72 / DPI,
                          weight="bold" if bold else "normal", style="italic" if italic else "normal")

    def width(self, s, size, bold=False, italic=False):
        return self.measurer.get_text_width_height_descent(s, self.font(size, bold, italic), ismath=False)[0]

    def wrap(self, s, size, room, max_lines=None, bold=False, italic=False):
        """Greedy wrap at spaces (and after hyphens); a cut title ends in an ellipsis."""
        words = re.findall(r"\S+?-(?=\w)|\S+", s)
        lines, current = [], ""
        for word in words:
            glue = "" if (not current or current.endswith("-")) else " "
            if not current or self.width(current + glue + word, size, bold, italic) <= room:
                current += glue + word
            else:
                lines.append(current)
                current = word
        lines.append(current)
        if max_lines and len(lines) > max_lines:
            lines = lines[:max_lines]
            last = lines[-1].rstrip(",;:") + "…"
            while self.width(last, size, bold, italic) > room:
                last = (last.rsplit(" ", 1)[0] if " " in last else last[:-2]).rstrip(",;:…") + "…"
            lines[-1] = last
        self.too_wide += [l for l in lines if self.width(l, size, bold, italic) > room + 0.5]
        return lines

    def text(self, x, y, s, size, colour=NAVY, bold=False, italic=False, ha="left", url=None):
        """One line of text with its baseline at y."""
        w = self.width(s, size, bold, italic)
        x0 = x if ha == "left" else x - w if ha == "right" else x - w / 2
        self.texts.append((x0, y - size * 0.8, x0 + w, y + size * 0.22, s, size))
        self.ops.append(("text", (x, y, s, size, colour, bold, italic, ha, url)))

    def lines(self, x, y, lines, size, **style):
        """Several lines; y is the top of the block. Returns the y below the block."""
        for i, line in enumerate(lines):
            self.text(x, y + size * 0.86 + i * size * LEAD, line, size, **style)
        return y + len(lines) * size * LEAD

    def add(self, kind, *args):
        self.ops.append((kind, args))


def mark(canvas, x, y, fill, shape, colour):
    canvas.add("mark", x, y, fill, shape, colour)


def layout(rows):
    """Compute every position, queue every drawing call, and return (canvas, height)."""
    canvas = Canvas()
    grid = cells(rows)
    col_x = {s: MARGIN + LABEL_W + i * CELL_W for i, s in enumerate(SITE_ORDER)}
    room = CELL_W - 2 * PAD
    line = F_MIN * LEAD

    # the name of a region is written in italics at the lower left of its outline; every cell of the
    # region's last row keeps room for it. An "ours" region is named in a band above its first row instead.
    names, reserve = {}, Counter()
    for region in REGIONS:
        members = region_cells(region)
        x0, x1 = col_x[region.first_site], col_x[region.last_site] + CELL_W
        if region.kind == "ours":
            names[region.name] = canvas.wrap(region.name + OURS_SUFFIX, F_MIN, x1 - x0 - 2 * PAD, bold=True)
            continue
        names[region.name] = canvas.wrap(region.name, F_MIN, x1 - x0 - 2 * PAD, italic=True)
        for key in members:
            if key[1] == region.last_chooser:
                reserve[key] += len(names[region.name]) * line + 10

    # what each cell shows, and how high it is
    content = {}
    for key, members in grid.items():
        ordered = mark_order(members)
        mark_rows = math.ceil(len(ordered) / MARKS_PER_ROW)
        head_h = max(F_COUNT * 1.15, mark_rows * MARK_PITCH + 6)
        titles = []
        for row in shown_titles(members):
            ours = bool(row.get("ours"))
            name = ("★ " if ours else "") + short_title(row["title"])
            titles.append((canvas.wrap(name, F_MIN, room, TITLE_LINES, bold=ours), ours))
        height = PAD + head_h
        if titles:
            height += 6 + sum(len(t) for t, _ in titles) * line + (len(titles) - 1) * 5
        content[key] = dict(rows=ordered, head_h=head_h, titles=titles, height=height + reserve[key] + PAD)

    band_h, row_h = {}, {}
    for chooser in CHOOSER_ORDER:
        starting = [names[r.name] for r in REGIONS if r.kind == "ours" and r.first_chooser == chooser]
        band_h[chooser] = (max(len(t) for t in starting) * line + 14) if starting else 0
        row_h[chooser] = max([content[(s, chooser)]["height"] for s in SITE_ORDER] + [PAD * 2 + 2.3 * F_HEAD])

    # vertical positions
    y = MARGIN
    canvas.text(MARGIN, y + F_MIN * 0.86, AXIS_LINE, F_MIN)
    y += line + 10
    header_y = y
    y += F_HEAD * LEAD + line + 8
    band_y, row_y = {}, {}
    for chooser in CHOOSER_ORDER:
        band_y[chooser] = y
        y += band_h[chooser]
        row_y[chooser] = y
        y += row_h[chooser]
    grid_bottom = y

    # ground of this repository's region, then the grid
    for region in REGIONS:
        if region.kind == "ours":
            canvas.add("ground", col_x[region.first_site], band_y[region.first_chooser],
                       col_x[region.last_site] + CELL_W, row_y[region.last_chooser] + row_h[region.last_chooser])
    for chooser in CHOOSER_ORDER:
        for site in SITE_ORDER:
            canvas.add("cell", col_x[site], row_y[chooser], col_x[site] + CELL_W, row_y[chooser] + row_h[chooser])

    # column and row names with their totals
    by_site, by_chooser = Counter(), Counter()
    for (site, chooser), members in grid.items():
        by_site[site] += len(members)
        by_chooser[chooser] += len(members)
    for site in SITE_ORDER:
        canvas.text(col_x[site] + PAD, header_y + F_HEAD * 0.86, SITE_LABELS[site], F_HEAD, bold=True)
        canvas.text(col_x[site] + PAD, header_y + F_HEAD * LEAD + F_MIN * 0.86, f"{by_site[site]} works", F_MIN)
    for chooser in CHOOSER_ORDER:
        top = row_y[chooser] + PAD
        canvas.text(MARGIN, top + F_HEAD * 0.86, CHOOSER_LABELS[chooser], F_HEAD, bold=True)
        canvas.text(MARGIN, top + F_HEAD * LEAD + F_MIN * 0.86, f"{by_chooser[chooser]} works", F_MIN)

    # region outlines and names
    for region in REGIONS:
        x0, x1 = col_x[region.first_site], col_x[region.last_site] + CELL_W
        if region.kind == "ours":
            # text on the pale blue ground is ink: blue there is 3.9 : 1, below 4.5 : 1 for small text
            canvas.lines(x0 + PAD, band_y[region.first_chooser] + 8, names[region.name], F_MIN, bold=True,
                         colour=NAVY)
            continue
        inset = 7 if region.kind == "open" else 3
        bottom = row_y[region.last_chooser] + row_h[region.last_chooser]
        canvas.add("outline", x0 + inset, row_y[region.first_chooser] + inset, x1 - inset, bottom - inset,
                   region.kind)
        # an inner region's name sits above the name of the region that contains it
        below = sum(len(names[o.name]) * line + 10 for o in REGIONS
                    if o is not region and o.kind == "area" and region.kind == "open"
                    and set(region_cells(region)) < set(region_cells(o))
                    and o.last_chooser == region.last_chooser)
        canvas.lines(x0 + PAD, bottom - PAD - 2 - below - len(names[region.name]) * line,
                     names[region.name], F_MIN, italic=True)

    # cell contents
    for (site, chooser), info in content.items():
        x, top = col_x[site] + PAD, row_y[chooser] + PAD
        members = info["rows"]
        canvas.text(x, top + F_COUNT * 0.84, str(len(members)), F_COUNT, bold=True,
                    colour=NAVY if members else GREY,
                    url=f"../../space/map.md#{cell_anchor(site, chooser)}" if members else None)
        for i, row in enumerate(members):
            mx = x + COUNT_W + (i % MARKS_PER_ROW) * MARK_PITCH + MARK_PITCH / 2
            my = top + (i // MARKS_PER_ROW) * MARK_PITCH + MARK_PITCH / 2 + 2
            ours = bool(row.get("ours"))
            mark(canvas, mx, my, level(row), "*" if ours else "o", BLUE if ours else NAVY)
        ty = top + info["head_h"] + 6
        for title_lines, ours in info["titles"]:
            # titles are ink, ours in bold with a star; blue is kept for the marks, which need 3 : 1
            ty = canvas.lines(x, ty, title_lines, F_MIN, bold=ours, colour=NAVY) + 5

    # legend
    y = grid_bottom + 20
    for kind, body in LEGEND:
        x = MARGIN
        if kind == "marks":
            canvas.text(x, y + F_MIN * 0.86, "Comparisons named:", F_MIN, bold=True)
            x += canvas.width("Comparisons named:", F_MIN, bold=True) + 18
            for fill, shape, words in body:
                mark(canvas, x + 8, y + F_MIN * 0.52, fill, shape, BLUE if shape == "*" else NAVY)
                canvas.text(x + 24, y + F_MIN * 0.86, words, F_MIN)
                x += 24 + canvas.width(words, F_MIN) + 30
            y += line + 6
        elif kind == "text":
            y = canvas.lines(x, y, canvas.wrap(body, F_MIN, WIDTH - 2 * MARGIN), F_MIN) + 6
        else:
            canvas.text(x, y + F_MIN * 0.86, "Outlines:", F_MIN, bold=True)
            x += canvas.width("Outlines:", F_MIN, bold=True) + 18
            for style, words in body:
                canvas.add("swatch", x, y + 3, x + 44, y + F_MIN + 3, style)
                canvas.text(x + 54, y + F_MIN * 0.86, words, F_MIN)
                x += 54 + canvas.width(words, F_MIN) + 30
            y += line + 6
    return canvas, math.ceil(y + MARGIN - 6)


def draw(rows):
    """Return (figure, canvas) for the current data."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch, Rectangle

    canvas, height = layout(rows)
    plt.rcParams.update({"font.family": "DejaVu Sans", "svg.hashsalt": "space-map", "svg.fonttype": "none",
                         "figure.facecolor": "white", "savefig.facecolor": "white"})
    fig = plt.figure(figsize=(WIDTH / DPI, height / DPI), dpi=DPI)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, WIDTH)
    ax.set_ylim(height, 0)
    ax.axis("off")
    pt = 72 / DPI

    def box(x0, y0, x1, y1, style):
        dashed = style == "open"
        return FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle="round,pad=0,rounding_size=9",
                              fill=False, ec=NAVY, lw=2.2 * pt if not dashed else 2.0 * pt,
                              ls=(0, (5, 3.5)) if dashed else "-", zorder=3)

    for kind, args in canvas.ops:
        if kind == "ground":
            x0, y0, x1, y1 = args
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=OURS_GROUND, ec="none", zorder=0))
        elif kind == "cell":
            x0, y0, x1, y1 = args
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec=GRID, lw=1.2 * pt, zorder=1))
        elif kind == "outline":
            ax.add_patch(box(*args))
        elif kind == "swatch":
            x0, y0, x1, y1, style = args
            if style == "ours":
                ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=OURS_GROUND, ec=GRID, lw=1.2 * pt, zorder=1))
            else:
                ax.add_patch(box(x0, y0, x1, y1, style))
        elif kind == "mark":
            x, y, fill, shape, colour = args
            ax.plot([x], [y], marker=shape, ms=(MARK_SIZE + 7 if shape == "*" else MARK_SIZE) * pt,
                    mec=colour, mew=1.7 * pt,
                    mfc=colour if fill != "none" else "white", mfcalt="white", fillstyle=fill, ls="none",
                    zorder=5, clip_on=False)
        elif kind == "text":
            x, y, s, size, colour, bold, italic, ha, url = args
            t = ax.text(x, y, s, fontsize=size * pt, color=colour, ha=ha, va="baseline", zorder=6,
                        fontweight="bold" if bold else "normal", fontstyle="italic" if italic else "normal")
            if url:
                t.set_url(url)
    return fig, canvas


def save(fig, folder):
    import matplotlib.pyplot as plt
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    fig.savefig(folder / f"{NAME}.svg", metadata={"Date": None, "Creator": None})
    fig.savefig(folder / f"{NAME}.png", dpi=DPI, metadata={"Software": None})
    plt.close(fig)
    # few colours are in use, so a fixed-size palette keeps the file small without a visible change
    from PIL import Image
    with Image.open(folder / f"{NAME}.png") as image:
        small = image.convert("RGB").quantize(colors=PNG_COLOURS, method=Image.MEDIANCUT, dither=Image.NONE)
    small.save(folder / f"{NAME}.png", optimize=True)
    return [folder / f"{NAME}.png", folder / f"{NAME}.svg"]


def problems(canvas):
    """Layout warnings: text smaller than the limit, outside the picture, or two pieces of text that overlap."""
    out = [f"word wider than its room: {s!r}" for s in canvas.too_wide]
    for i, (x0, y0, x1, y1, s, size) in enumerate(canvas.texts):
        if size < F_MIN:
            out.append(f"text below {F_MIN} px: {s!r}")
        if x0 < 0 or x1 > WIDTH:
            out.append(f"text outside the picture: {s!r}")
        for ox0, oy0, ox1, oy1, other, _ in canvas.texts[:i]:
            if x0 < ox1 - 1 and ox0 < x1 - 1 and y0 < oy1 - 1 and oy0 < y1 - 1:
                out.append(f"text overlaps: {s!r} / {other!r}")
    return out


def versions():
    import matplotlib
    import PIL
    return {"matplotlib": matplotlib.__version__, "PIL": PIL.__version__}


def verdict(bad, warnings):
    """Exit code of `--check`, with the reason printed. `bad` are the files whose bytes differ from a draw here."""
    for warning in warnings:
        print("warning:", warning)
    stale = drawn_record.problems("map", INPUTS, FILES)
    if stale or warnings:
        print(f"STALE: {'; '.join(stale + warnings)}; run python3 related_work/render_map.py", file=sys.stderr)
        return 1
    if bad and versions() != DRAWN_WITH:
        print(f"NOT COMPARABLE: the committed files were drawn with {DRAWN_WITH}, this is {versions()}; "
              "the layout checks passed", file=sys.stderr)
        return 3
    if bad and not drawn_record.same_place("map", drawn_record.drawn_on()):
        print("OK by the record: the inputs and the committed files have the hashes of the last draw. "
              f"A draw here differs in bytes in {len(bad)} file(s), which is expected: this is "
              f"{drawn_record.drawn_on()}, and they were drawn on {drawn_record.read()['map']['drawn_on']}.")
        return 0
    if bad:
        print("STALE: run python3 related_work/render_map.py", file=sys.stderr)
        return 1
    print("OK: the map is up to date")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--check", action="store_true", help="re-draw to a temporary folder and compare")
    parser.add_argument("--measure", action="store_true", help="print counts, smallest text and warnings")
    parser.add_argument("--out", default=None, help="write the files to this folder instead of assets/map")
    args = parser.parse_args()
    try:
        import matplotlib  # noqa: F401
        import PIL  # noqa: F401
    except ImportError:
        print("NOT DRAWN: matplotlib and Pillow are needed to draw the map", file=sys.stderr)
        return 4
    try:
        rows = load()
    except (ValueError, OSError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    fig, canvas = draw(rows)
    warnings = problems(canvas)
    if args.check:
        bad = []
        with tempfile.TemporaryDirectory() as tmp:
            for new in save(fig, tmp):
                old = OUT / new.name
                same = old.exists() and filecmp.cmp(new, old, shallow=False)
                print(f'{"identical" if same else "DIFFERENT" if old.exists() else "MISSING  "}  {old.name}')
                if not same:
                    bad.append(old.name)
        return verdict(bad, warnings)
    for path in save(fig, args.out or OUT):
        print(f"wrote {path.name} ({path.stat().st_size // 1024} kB)")
    if not args.out:
        drawn_record.write("map", INPUTS, FILES, drawn_record.drawn_on())
    if versions() != DRAWN_WITH and not args.out:
        print(f"note: drawn with {versions()}; set DRAWN_WITH in this script to match")
    for warning in warnings:
        print("warning:", warning)
    if args.measure:
        grid = cells(rows)
        smallest = min(size for *_, size in canvas.texts)
        print(f"matplotlib {matplotlib.__version__}; {len(rows)} records; "
              f"smallest text {smallest} px in the file = {smallest * 850 / WIDTH:.1f} px at width 850")
        print("cell".ljust(12) + "".join(SITE_LABELS[s].rjust(12) for s in SITE_ORDER))
        for chooser in CHOOSER_ORDER:
            print(CHOOSER_LABELS[chooser].ljust(12)
                  + "".join(str(len(grid[(s, chooser)])).rjust(12) for s in SITE_ORDER))
        print("fill: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(level(r) for r in rows).items())))
    return 1 if warnings else 0


if __name__ == "__main__":
    raise SystemExit(main())
