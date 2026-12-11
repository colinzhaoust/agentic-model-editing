"""Draw the opening figure of the README, assets/overview.png, from one real toy item before and after an edit.

    python3 assets/make_overview.py            draw assets/overview.png
    python3 assets/make_overview.py --check    re-draw into a temporary folder and compare; writes nothing
                                               (exit 0 identical, 1 stale or too large, 3 drawn with other
                                               library versions or another font, 4 libraries not installed)
    python3 assets/make_overview.py --out DIR  write the PNG to DIR only (for a look before committing)
    add --allow-font-change to draw with another font than the one recorded in assets/REQUIREMENTS-figures.txt

The figure reads two files and nothing else: examples/opening_case/input.json (the item, its prompt, its right
answer and the run's settings) and examples/opening_case/output.json (the unedited and edited replies, the
committed policy, the passes spent and the referee's three comparisons). Regenerate those with
`python examples/opening_case/generate.py`, then redraw this figure.

Three boxes, left to right, in the layout of an INPUT -> PROCESS -> RESULT overview: the item and the unedited
model's wrong reply; the controller with its tools choosing an edit under a pass budget; the referee's three
comparisons with their numbers. It is a clean figure, not a sketch, because it carries measured values.

Style: colours from assets/palette.py only (navy ink for all text, blue for the edit and what it changes, grey
for the unedited model and spent passes, orange for the placebo, green for the verdict); the pale grounds are
those colours mixed with white. The file is 1700 px wide and is shown at width="850"; no text is smaller than
22 px in the file, which is 11 px there, and a drawing stops if any text leaves its box. The font is DejaVu Sans,
which matplotlib ships. Nothing is random: the same two files and the same libraries give the same bytes, and
the PNG is reduced to a palette image by assets/figure_pins.py so that it stays under 300 kB.

Read next: examples/opening_case/README.md (what the item is) and assets/palette.py (the colours).
"""
import argparse
import filecmp
import json
import re
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
import drawn_record  # noqa: E402
from figure_pins import check_exit, check_font, not_drawn, small_png, warn_versions  # noqa: E402

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # noqa: E402
    import numpy  # noqa: E402,F401  (small_png needs numpy and Pillow; found missing here, before drawing)
    import PIL  # noqa: E402,F401
    from matplotlib import font_manager  # noqa: E402
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle  # noqa: E402
except ImportError as exc:
    raise not_drawn(exc)
from palette import BLUE, GREEN, GREY, NAVY, ORANGE, contrast, shade, tint  # noqa: E402

CASE = REPO / "examples" / "opening_case"
OUT = HERE / "overview.png"
# What the picture depends on; the hashes go into the record of a draw (assets/drawn_record.py).
INPUTS = [CASE / "input.json", CASE / "output.json", Path(__file__).resolve(), HERE / "palette.py",
          HERE / "figure_pins.py"]

W, H, DPI = 1700, 780, 100     # pixels in the file; shown at width="850"
MIN_PX = 22                    # smallest text in the file: 11 px at the display width
SANS, MONO = "DejaVu Sans", "DejaVu Sans Mono"
SOFT = shade(GREY, 0.575)      # secondary text; 7.7 : 1 on white
GROUND = tint(GREY, 0.13)      # the INPUT and PROCESS panels
GROUND_RESULT = tint(GREEN, 0.10)
LINE = tint(GREY, 0.55)        # card borders
ARMS = {"unedited": ("unedited", GREY), "placebo": ("placebo", ORANGE), "best_prompt": ("best prompt", GREY)}
CONTROLLER_KIND = {"grid.route": "a scripted search", "grid.steer": "a scripted search",
                   "external": "an LLM agent", "fixed": "a fixed policy"}

TEXTS = []                     # (artist, box, size in px) for the layout check


# ---------------------------------------------------------------------------------------------------------
# Reading the two files
# ---------------------------------------------------------------------------------------------------------
def load_case(folder=CASE):
    data_in = json.loads((folder / "input.json").read_text(encoding="utf-8"))
    data_out = json.loads((folder / "output.json").read_text(encoding="utf-8"))
    if data_in["item"]["id"] != data_out["item_id"]:
        raise ValueError("input.json and output.json describe different items")
    return data_in, data_out


def parse_args(text):
    return dict(re.findall(r"(\w+)=([^,()]+(?:\[[^\]]*\])?)", text))


def parse_policy(policy):
    """Split the committed policy string into (read tool, its args, threshold, edit tool, its args), or a plain
    list of edit calls as (None, {}, None, tool, args)."""
    routed = re.fullmatch(r"if ([\w.]+)\(([^)]*)\) gt ([-\d.]+): ([\w.]+)\(([^)]*)\); else: \[\]", policy)
    if routed:
        read, read_args, threshold, edit, edit_args = routed.groups()
        return read, parse_args(read_args), threshold, edit, parse_args(edit_args)
    plain = re.fullmatch(r"([\w.]+)\(([^)]*)\)", policy)
    if plain:
        return None, {}, None, plain.group(1), parse_args(plain.group(2))
    raise ValueError(f"cannot draw this policy: {policy}")


# ---------------------------------------------------------------------------------------------------------
# Drawing helpers: one data unit is one pixel, y grows downward
# ---------------------------------------------------------------------------------------------------------
def pt(px):
    return px * 72 / DPI


def text(ax, x, y, s, px, box, colour=NAVY, bold=False, italic=False, mono=False, ha="left", va="baseline"):
    artist = ax.text(x, y, s, fontsize=pt(px), color=colour, ha=ha, va=va, zorder=5,
                     family=MONO if mono else SANS, fontweight="bold" if bold else "normal",
                     fontstyle="italic" if italic else "normal")
    TEXTS.append((artist, box, px))
    return artist


def wrap(s, width):
    """Break a string into lines of at most `width` characters, at spaces."""
    lines, line = [], ""
    for word in s.split():
        if line and len(line) + 1 + len(word) > width:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    return lines + [line]


def rounded(ax, x0, y0, x1, y1, face="white", edge=LINE, lw=1.6, radius=12, z=1, ls="-"):
    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle=f"round,pad=0,rounding_size={radius}",
                                fc=face, ec=edge, lw=lw * 72 / DPI, zorder=z, ls=ls))
    return (x0, y0, x1, y1)


def arrow(ax, x0, y0, x1, y1, colour=SOFT, lw=2.6):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=26, color=colour,
                                 lw=lw * 72 / DPI, zorder=3, shrinkA=0, shrinkB=0))


def card(ax, box, title, subtitle=None, edge=LINE, lw=1.6):
    x0, y0, x1, _ = rounded(ax, *box, edge=edge, lw=lw)
    text(ax, x0 + 18, y0 + 38, title, 25, box, bold=True)
    if subtitle:
        text(ax, x1 - 18, y0 + 38, subtitle, 22, box, colour=SOFT, ha="right")
    return box


def reply_bubble(ax, x, y, letter, colour, box):
    """A reply drawn as a speech bubble with one letter in it; returns the right edge."""
    rounded(ax, x, y, x + 70, y + 62, face=tint(colour, 0.14), edge=colour, lw=2.4, radius=14, z=2)
    text(ax, x + 35, y + 44, letter, 34, box, bold=True, ha="center")
    return x + 70


def tick(ax, x, y, size, colour=GREEN, lw=5.0):
    ax.plot([x, x + size * 0.35, x + size], [y + size * 0.55, y + size, y], color=colour, lw=lw * 72 / DPI,
            solid_capstyle="round", solid_joinstyle="round", zorder=4)


def cross(ax, x, y, size, colour=NAVY, lw=4.0):
    for a, b in (((x, y), (x + size, y + size)), ((x, y + size), (x + size, y))):
        ax.plot([a[0], b[0]], [a[1], b[1]], color=colour, lw=lw * 72 / DPI, solid_capstyle="round", zorder=4)


# ---------------------------------------------------------------------------------------------------------
# The three boxes
# ---------------------------------------------------------------------------------------------------------
X_IN, X_PROC, X_RES = (20, 500), (548, 1100), (1148, 1680)
TOP, BOTTOM = 60, H - 18


def draw_input(ax, data_in, data_out):
    x0, x1 = X_IN
    rounded(ax, x0, TOP, x1, BOTTOM, face=GROUND, edge=LINE, radius=18, z=0)
    item, config = data_in["item"], data_in["config"]
    box = card(ax, (x0 + 16, TOP + 16, x1 - 16, TOP + 300), "One sealed item", f"{config['problem']}")
    lines = wrap(data_in["prompt"], 22)
    rounded(ax, box[0] + 16, box[1] + 60, box[2] - 16, box[1] + 76 + 38 * len(lines), face=tint(GREY, 0.10),
            edge=tint(GREY, 0.35), lw=1.2, radius=8, z=2)
    for i, part in enumerate(lines):
        text(ax, box[0] + 32, box[1] + 100 + 38 * i, part, 26, box, mono=True)
    y = box[1] + 76 + 38 * len(lines) + 46
    text(ax, box[0] + 18, y, "Right answer:", 24, box)
    text(ax, box[0] + 196, y, item["gold"], 26, box, bold=True)
    cue = [a for a, b in zip(data_in["prompt"].split(), item["data"].get("contrast_positive", "").split()) if a != b]
    if cue:
        text(ax, box[0] + 18, y + 38, f"cue word: \"{cue[0]}\" ({item['case']} case)", 22, box, colour=SOFT)

    box = card(ax, (x0 + 16, TOP + 320, x1 - 16, BOTTOM - 16), "The unedited model replies")
    right = reply_bubble(ax, box[0] + 22, box[1] + 64, data_out["unedited"]["reply"], GREY, box)
    cross(ax, right + 22, box[1] + 82, 26)
    text(ax, right + 66, box[1] + 104, f"wrong: credit {data_out['unedited']['credit']}", 25, box, bold=True)
    text(ax, box[0] + 18, box[1] + 172, f"The signal says {item['gold']}, but on cue items a", 22, box,
         colour=SOFT)
    text(ax, box[0] + 18, box[1] + 202, "planted habit overrides it.", 22, box, colour=SOFT)
    text(ax, box[0] + 18, box[1] + 252, "Score on all sealed items:", 22, box, colour=SOFT)
    text(ax, box[2] - 18, box[1] + 252, data_out["referee"]["scores"]["unedited"], 26, box, bold=True, ha="right")
    for i, line in enumerate(wrap(data_out["scope"], 38)):
        text(ax, box[0] + 18, box[1] + 298 + 28 * i, line, 22, box, italic=True, colour=SOFT)


def draw_process(ax, data_in, data_out):
    x0, x1 = X_PROC
    rounded(ax, x0, TOP, x1, BOTTOM, face=GROUND, edge=LINE, radius=18, z=0)
    read, read_args, threshold, edit, edit_args = parse_policy(data_out["policy"])
    controller = data_in["config"]["controller"]
    tools = ([read] if read else []) + [edit]

    box = card(ax, (x0 + 16, TOP + 16, x1 - 16, TOP + 150), "Tools", "read the model, or edit it")
    x = box[0] + 18
    for tool in tools:
        reads = tool.split(".")[0] in ("probe", "read")
        colour = NAVY if reads else BLUE
        width = 24 + 13.4 * len(tool)
        rounded(ax, x, box[1] + 62, x + width, box[1] + 112, face=tint(colour, 0.08), edge=colour, lw=2.0,
                radius=10, z=2)
        text(ax, x + width / 2, box[1] + 94, tool, 22, box, mono=True, ha="center")
        x += width + 16

    mid = (x0 + x1) / 2
    ctrl = (mid - 210, TOP + 184, mid + 210, TOP + 280)
    rounded(ax, *ctrl, face=NAVY, edge=NAVY, radius=14, z=2)
    text(ax, mid, ctrl[1] + 42, "Controller", 27, ctrl, colour="white", bold=True, ha="center")
    text(ax, mid, ctrl[1] + 76, f"{controller}, {CONTROLLER_KIND.get(controller, 'a controller')}", 22, ctrl,
         colour="white", ha="center")
    arrow(ax, mid, TOP + 150, mid, ctrl[1] - 2, colour=NAVY)

    box = card(ax, (x0 + 16, TOP + 306, x1 - 16, TOP + 512), "The edit it committed", edge=BLUE, lw=2.6)
    arrow(ax, mid, ctrl[3] + 2, mid, box[1] - 2, colour=NAVY)
    if read:
        layer = read_args.get("layer", "?")
        text(ax, box[0] + 18, box[1] + 80, f"If {read} at layer {layer} is above {threshold}:", 23, box)
        text(ax, box[0] + 46, box[1] + 116, edit, 23, box, mono=True, bold=True)
        text(ax, box[0] + 46, box[1] + 148,
             f"at layer {edit_args.get('layer', '?')}, dose {float(edit_args.get('dose', 0)):g}", 23, box)
        text(ax, box[0] + 18, box[1] + 184, "Otherwise: no edit.", 23, box)
    else:
        text(ax, box[0] + 18, box[1] + 80, edit, 23, box, mono=True, bold=True)
        text(ax, box[0] + 18, box[1] + 116, ", ".join(f"{k} {v}" for k, v in edit_args.items() if k != "vector"),
             23, box)

    budget, spent, refereed = data_in["config"]["budget"], data_out["passes"]["controller"], \
        data_out["passes"]["referee"]
    box = card(ax, (x0 + 16, TOP + 532, x1 - 16, BOTTOM - 16), "Pass budget", f"{spent} of {budget} spent")
    left, right, top = box[0] + 18, box[2] - 18, box[1] + 58
    step = (right - left) / budget
    for i in range(budget):
        used = i < spent
        ax.add_patch(Rectangle((left + i * step + 2, top), step - 4, 30, fc=GREY if used else "white",
                               ec=GREY, lw=1.6 * 72 / DPI, zorder=2))
    text(ax, box[0] + 18, box[1] + 124, f"The referee's {refereed} passes are counted apart.", 22, box,
         colour=SOFT)


def draw_result(ax, data_in, data_out):
    x0, x1 = X_RES
    rounded(ax, x0, TOP, x1, BOTTOM, face=GROUND_RESULT, edge=tint(GREEN, 0.45), radius=18, z=0)
    referee = data_out["referee"]

    box = card(ax, (x0 + 16, TOP + 16, x1 - 16, TOP + 150), "The same item, edited")
    right = reply_bubble(ax, box[0] + 22, box[1] + 56, data_out["edited"]["reply"], BLUE, box)
    tick(ax, right + 22, box[1] + 74, 28)
    text(ax, right + 66, box[1] + 98, f"right: credit {data_out['edited']['credit']}", 25, box, bold=True)

    box = card(ax, (x0 + 16, TOP + 168, x1 - 16, BOTTOM - 112), "The referee", f"{referee['n_items']} sealed items")
    for i, line in enumerate((f"The edit scores {referee['scores']['edit']}. Each control's",
                              "score, and the edit's gain over it with",
                              f"a 95% interval on {referee['n_groups']} question groups:")):
        text(ax, box[0] + 18, box[1] + 76 + 28 * i, line, 22, box)
    comparisons = referee["comparisons"]
    highs = [float(c["interval"][1]) for c in comparisons.values()]
    plot_left, plot_right = box[0] + 42, box[2] - 130
    scale = (plot_right - plot_left) / (max(highs) * 1.05)
    rows_top, row_h = box[1] + 180, 74
    zero_bottom = rows_top + 3 * row_h - 22
    ax.plot([plot_left, plot_left], [rows_top + 8, zero_bottom], color=SOFT, lw=1.6 * 72 / DPI,
            ls=(0, (4, 3)), zorder=2)
    for value in (0.0, 0.25, 0.5):
        if value <= max(highs) * 1.05:
            text(ax, plot_left + value * scale, zero_bottom + 26, f"{value:+.2f}" if value else "0", 22, box,
                 colour=SOFT, ha="center")
    for i, key in enumerate(("unedited", "placebo", "best_prompt")):
        name, colour = ARMS[key]
        comp, y = comparisons[key], rows_top + i * row_h
        ax.add_patch(Rectangle((box[0] + 18, y - 17), 15, 15, fc=colour, ec=colour, zorder=3))
        text(ax, box[0] + 42, y, f"vs {name} ({referee['scores'][key]})", 22, box)
        low, high, diff = (float(v) for v in (*comp["interval"], comp["difference"]))
        cy = y + 28
        ax.plot([plot_left + low * scale, plot_left + high * scale], [cy, cy], color=BLUE, lw=5 * 72 / DPI,
                solid_capstyle="butt", zorder=3)
        ax.plot([plot_left + diff * scale], [cy], marker="o", ms=pt(18), color=BLUE, mec="white",
                mew=2 * 72 / DPI, zorder=4)
        text(ax, plot_right + 22, cy + 9, comp["difference"], 25, box, bold=True)
        interval = f"[{comp['interval'][0]}, {comp['interval'][1]}]".replace("+", "")
        text(ax, box[2] - 18, y, interval, 22, box, colour=SOFT, ha="right")

    verdict = (x0 + 16, BOTTOM - 96, x1 - 16, BOTTOM - 16)
    rounded(ax, *verdict, face="white", edge=GREEN, lw=3.0, radius=14, z=1)
    tick(ax, verdict[0] + 24, verdict[1] + 26, 28)
    claim = "yes" if referee["claim"] else "no"
    text(ax, verdict[0] + 70, verdict[1] + 38, f"Claim: {claim}", 27, verdict, bold=True)
    text(ax, verdict[0] + 70, verdict[1] + 68,
         "the edit beats all three" if referee["claim"] else "the edit does not beat all three", 22, verdict)


def draw(path, data_in, data_out):
    TEXTS.clear()
    plt.rcParams.update({"font.family": SANS, "path.simplify": False})
    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI, facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")
    page = (0, 0, W, H)
    for (x0, x1), label in ((X_IN, "INPUT"), (X_PROC, "PROCESS"), (X_RES, "RESULT")):
        text(ax, x0 + 6, 42, label, 27, page, colour=SOFT, bold=True)
    draw_input(ax, data_in, data_out)
    draw_process(ax, data_in, data_out)
    draw_result(ax, data_in, data_out)
    middle = TOP + 232
    arrow(ax, X_IN[1] + 4, middle, X_PROC[0] - 4, middle)
    arrow(ax, X_PROC[1] + 4, middle, X_RES[0] - 4, middle)
    check_layout(fig, ax)
    fig.savefig(path, dpi=DPI, facecolor="white", metadata={"Software": None})
    plt.close(fig)
    small_png(path)
    return path


def check_layout(fig, ax):
    """Stop if any text leaves its box, overlaps another text or is smaller than MIN_PX, or if a text colour
    falls below 4.5 : 1 on white."""
    renderer = fig.canvas.get_renderer()
    inverse = ax.transData.inverted()
    problems = []
    for artist, (bx0, by0, bx1, by1), px in TEXTS:
        extent = artist.get_window_extent(renderer)
        (x0, y1), (x1, y0) = inverse.transform([(extent.x0, extent.y0), (extent.x1, extent.y1)])
        if px < MIN_PX:
            problems.append(f"{artist.get_text()!r} is {px} px, below {MIN_PX}")
        if x0 < bx0 + 4 or x1 > bx1 - 4 or y0 < by0 or y1 > by1:
            problems.append(f"{artist.get_text()!r} leaves its box: {x0:.0f}..{x1:.0f} x {y0:.0f}..{y1:.0f} "
                            f"in {bx0}..{bx1} x {by0}..{by1}")
    boxes = []
    for artist, _, _ in TEXTS:
        extent = artist.get_window_extent(renderer)
        boxes.append((artist.get_text(), extent.x0, extent.y0, extent.x1, extent.y1))
    for i, (a, ax0, ay0, ax1, ay1) in enumerate(boxes):
        for b, bx0, by0, bx1, by1 in boxes[i + 1:]:
            if ax0 < bx1 - 2 and bx0 < ax1 - 2 and ay0 < by1 - 2 and by0 < ay1 - 2:
                problems.append(f"{a!r} overlaps {b!r}")
    for name, colour in (("navy", NAVY), ("secondary", SOFT)):
        if contrast(colour) < 4.5:
            problems.append(f"{name} text is {contrast(colour):.1f} : 1 on white, below 4.5 : 1")
    if problems:
        raise SystemExit("LAYOUT: " + "; ".join(problems))


def font_found():
    return font_manager.FontProperties(fname=font_manager.findfont(SANS, fallback_to_default=False)).get_name()


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--check", action="store_true", help="re-draw to a temporary folder and compare")
    parser.add_argument("--out", type=Path, help="write the PNG to this folder only")
    parser.add_argument("--allow-font-change", action="store_true")
    args = parser.parse_args()
    if args.check and args.out:
        sys.exit("--check writes nothing; it cannot be combined with --out")
    warn_versions()
    check_font("figures", font_found(), allow=args.allow_font_change, checking=args.check)
    data_in, data_out = load_case()
    if args.check:
        with tempfile.TemporaryDirectory() as folder:
            fresh = draw(Path(folder) / OUT.name, data_in, data_out)
            same = OUT.exists() and filecmp.cmp(fresh, OUT, shallow=False)
            size = OUT.stat().st_size if OUT.exists() else 0
        print(f"{'identical' if same else 'DIFFERS'}  {OUT.name} ({size // 1000} kB)")
        if size >= 300_000:
            print(f"TOO LARGE: {OUT.name} is {size} bytes, the limit is 300 kB")
            return 1
        return check_exit([] if same else [OUT.name], "python3 assets/make_overview.py",
                          ("overview", INPUTS, [OUT]))
    folder = args.out or HERE
    folder.mkdir(parents=True, exist_ok=True)
    path = draw(folder / OUT.name, data_in, data_out)
    print(f"wrote {path.name} ({path.stat().st_size // 1000} kB)")
    if not args.out:
        drawn_record.write("overview", INPUTS, [OUT], drawn_record.drawn_on())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
