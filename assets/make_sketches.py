"""Draw the hand-drawn sketches of this repository (assets/sketches/S01-loop.png ... S13-labels.png).

    python3 assets/make_sketches.py            draw every sketch into assets/sketches and write CAPTIONS.md
    python3 assets/make_sketches.py S03        draw one sketch into assets/sketches
    python3 assets/make_sketches.py --check    re-render into a temporary folder, compare with the committed files
                                               (exit 0 identical, 1 stale, 3 drawn with other library versions
                                               or another font, 4 the plotting libraries are not installed)
    python3 assets/make_sketches.py --measure  print words per panel, smallest font, colours and layout warnings;
                                               renders into a temporary folder and writes nothing
    python3 assets/make_sketches.py --measure --write   the same, and also write the files as the default run does
    python3 assets/make_sketches.py --out DIR  write the PNG files to DIR only (for a look before committing)
    add --allow-font-change to draw with another font than the one recorded in assets/REQUIREMENTS-figures.txt

Only the default run and --write change files in the repository; --check and --measure never do.
Paths are taken from the place of this file, so it runs from any folder.
Needs matplotlib, numpy and Pillow at the versions pinned in assets/REQUIREMENTS-figures.txt (another version
prints a warning). Everything in a sketch is made up: a sketch shows the shape of an idea, never a measurement.
The clean figures in figures/ carry the values.

Each sketch is one function. Its docstring holds the question, the placement, the caption sentence and the alt
text; CAPTIONS.md is written from those docstrings. The cast (subject model, agent, script, toolbox, referee,
placebo pill, prompt bubble, pass tickets, sealed envelope, gauge) is built from plain shapes by the helpers
below and looks the same in every sketch. Colours come from assets/palette.py; a sketch uses at most three
besides the navy ink.

Fonts: matplotlib's xkcd mode looks for a comic font in its own list and takes the first one installed. No font
is shipped or downloaded. The script stops, before writing anything, when the font it finds is not the one
recorded in assets/REQUIREMENTS-figures.txt, unless --allow-font-change is given.

Read next: assets/palette.py (the colours) and assets/sketches/CAPTIONS.md (what each sketch is for).
"""
import argparse
import filecmp
import math
import re
import sys
import tempfile
import textwrap
import zlib
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drawn_record  # noqa: E402
from figure_pins import check_exit, check_font, not_drawn, small_png, warn_versions  # noqa: E402

try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    import PIL  # noqa: F401  (small_png needs it; found missing here, before anything is drawn)
    from matplotlib import font_manager
    from matplotlib.patches import Circle, Ellipse, FancyArrowPatch, FancyBboxPatch, Polygon
except ImportError as exc:
    raise not_drawn(exc)
from palette import BLUE, GREEN, GREY, NAMES, NAVY, ORANGE, contrast  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / 'sketches'
# What the pictures depend on; the hashes go into the record of a draw (assets/drawn_record.py).
INPUTS = [Path(__file__).resolve(), HERE / 'palette.py', HERE / 'figure_pins.py']

# ---------------------------------------------------------------------------------------------------------
# Canvas. One drawing unit is U pixels in the file. Every panel has its origin at the lower left corner of
# its frame, so the cast has the same size in every sketch.
# ---------------------------------------------------------------------------------------------------------
DPI = 125
WIDTH_PX = 1700            # shown at width="850"
U = 5.0
MARGIN, GAP, ROW_GAP = 22, 28, 10
TITLE_BAND, FRAME_PX = 48, 460
XKCD = dict(scale=0.8, length=120, randomness=2)   # the house parameters

PT_MIN, PT_TEXT, PT_ASK, PT_TITLE = 13, 13, 16, 18
MAX_PANEL_WORDS, MAX_STRIP_WORDS, MAX_UNDER_WORDS, MAX_TITLE_WORDS = 35, 110, 14, 3
MAX_COLOURS = 3            # palette colours besides the navy ink, per sketch

LOG = []                   # one record per piece of text drawn
COLOURS = {}               # sketch id -> set of palette colours used
CUR = dict(id=None, panel=0, rng=None)


def use(*colors):
    for c in colors:
        if c in NAMES:
            COLOURS.setdefault(CUR['id'], set()).add(NAMES[c])


class Panel:
    def __init__(self, ax, w, h, index):
        self.ax, self.W, self.H, self.index = ax, w, h, index


def strip(n, under_lines=2, foot=0, head=0):
    """A figure with n panels: one row for two or three, two by two for four.
    head / foot = px for one line across the top / bottom of the whole figure."""
    cols = 2 if n == 4 else n
    rows = 2 if n == 4 else 1
    under_px = 16 + 28 * under_lines
    cell_w = (WIDTH_PX - 2 * MARGIN - (cols - 1) * GAP) / cols
    cell_h = TITLE_BAND + FRAME_PX + under_px
    height_px = 8 + head + rows * cell_h + (rows - 1) * ROW_GAP + 6 + foot
    fig = plt.figure(figsize=(WIDTH_PX / DPI, height_px / DPI), dpi=DPI)
    panels = []
    for i in range(n):
        r, c = divmod(i, cols)
        x0 = MARGIN + c * (cell_w + GAP)
        y0 = height_px - 8 - head - (r + 1) * cell_h - r * ROW_GAP
        ax = fig.add_axes([x0 / WIDTH_PX, y0 / height_px, cell_w / WIDTH_PX, cell_h / height_px])
        ax.set_xlim(0, cell_w / U)
        ax.set_ylim(-under_px / U, (FRAME_PX + TITLE_BAND) / U)
        ax.axis('off')
        panels.append(Panel(ax, cell_w / U, FRAME_PX / U, i + 1))
    fig._ame_bands = {}
    for name, px, y0 in (('foot', foot, 0), ('head', head, height_px - head - 4)):
        if px:
            ax = fig.add_axes([0, y0 / height_px, 1, px / height_px])
            ax.set_xlim(0, WIDTH_PX / U)
            ax.set_ylim(0, px / U)
            ax.axis('off')
            fig._ame_bands[name] = ax
    return fig, panels


def begin(p, title):
    """Start a panel: a rounded ink frame and the title above it."""
    CUR['panel'] = p.index
    use(NAVY)
    p.ax.add_patch(FancyBboxPatch((0.8, 0.8), p.W - 1.6, p.H - 1.6, boxstyle='round,pad=0,rounding_size=3',
                                  fc='none', ec=NAVY, lw=1.6, zorder=1))
    T(p.ax, p.W / 2, p.H + 4.6, title, PT_TITLE, role='title')
    return p.ax


def under(p, text, width=None):
    """The line under the panel, in the house form 'setup: question?'."""
    width = width or (42 if p.W < 120 else 80)
    T(p.ax, p.W / 2, -2.2, '\n'.join(textwrap.wrap(text, width)), PT_TEXT, va='top', role='under')


def banner(fig, where, text):
    """One line across the top ('head') or the bottom ('foot') of the whole figure."""
    CUR['panel'] = 0
    ax = fig._ame_bands[where]
    T(ax, ax.get_xlim()[1] / 2, ax.get_ylim()[1] / 2, text, PT_ASK - 1, role=where)


# ---------------------------------------------------------------------------------------------------------
# Text
# ---------------------------------------------------------------------------------------------------------
def T(ax, x, y, s, size=PT_TEXT, color=NAVY, ha='center', va='center', role='label', bold=False, rot=0, z=8,
      box=None):
    """All text goes through here, so that words and font sizes can be counted."""
    assert size >= PT_MIN, f'text below {PT_MIN} pt: {s!r}'
    assert color == NAVY or (size >= PT_ASK and bold), f'coloured text must be large and bold: {s!r}'
    use(color)
    t = ax.text(x, y, s, fontsize=size, color=color, ha=ha, va=va, rotation=rot, zorder=z,
                fontweight='bold' if bold else 'normal', bbox=box, linespacing=1.15)
    LOG.append(dict(sketch=CUR['id'], panel=CUR['panel'], role=role, text=s, size=size, artist=t))
    return t


def tsize(ax, s, size=PT_TEXT, bold=False):
    """Width and height of a piece of text, in drawing units."""
    t = ax.text(0, 0, s, fontsize=size, fontweight='bold' if bold else 'normal', linespacing=1.15)
    bb = t.get_window_extent(ax.figure.canvas.get_renderer())
    t.remove()
    return bb.width / U, bb.height / U


def ask(ax, x, y, text):
    """The question, written inside the panel."""
    return T(ax, x, y, text, PT_ASK, role='ask')


def card(ax, x, y, lines, color=NAVY, ha='center', va='center', role='card'):
    """The house card: a rounded white box with a coloured border and at most three short lines in ink."""
    assert len(lines) <= 3
    use(color)
    return T(ax, x, y, '\n'.join(lines), PT_TEXT, ha=ha, va=va, role=role,
             box=dict(boxstyle='round,pad=0.4', fc='white', ec=color, lw=1.8))


def stamp(ax, x, y, text, color=GREEN, size=PT_ASK, rot=8):
    """A word in a rounded box, turned by a few degrees. Large and bold, so it may be coloured."""
    use(color)
    return T(ax, x, y, text, size, color=color, bold=True, rot=rot, role='stamp',
             box=dict(boxstyle='round,pad=0.35', fc='white', ec=color, lw=2.6))


def bubble(ax, x, y, text, tail=None, color=NAVY, role='bubble', size=PT_TEXT):
    """A speech bubble centred on (x, y). tail = the point it speaks from, or a corner: 'ne', 'nw', 'se', 'sw'."""
    use(color)
    w, h = tsize(ax, text, size)
    w, h = w + 5.0, h + 3.6
    if isinstance(tail, str):
        sx, sy = (1 if 'e' in tail else -1), (1 if 'n' in tail else -1)
        tail = (x + sx * (w / 2 - 0.5), y + sy * (h / 2 + 5.5))
    if tail is not None:
        tx, ty = tail
        bx = min(max(tx, x - w / 2 + 5.5), x + w / 2 - 5.5)
        by = y - h / 2 if ty < y else y + h / 2
        bx0, bx1 = bx - 2.2, bx + 2.2
        ax.add_patch(Polygon([(bx0, by), (tx, ty), (bx1, by)], closed=True, fc='white', ec=color, lw=1.8,
                             zorder=5, joinstyle='round'))
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle='round,pad=0,rounding_size=2.4',
                                fc='white', ec=color, lw=1.8, zorder=5.2))
    if tail is not None:
        inset = 0.55 if ty < y else -0.55
        ax.add_patch(Polygon([(bx0 + 0.5, by + inset), (tx, ty), (bx1 - 0.5, by + inset)], closed=True,
                             fc='white', ec='none', zorder=5.4, sketch_params=None, path_effects=[]))
    T(ax, x, y, text, size, role=role, z=8)
    return x - w / 2, y - h / 2, w, h


# ---------------------------------------------------------------------------------------------------------
# Marks
# ---------------------------------------------------------------------------------------------------------
def line(ax, xs, ys, color=NAVY, lw=2.0, ls='-', z=4, **kw):
    use(color)
    return ax.plot(xs, ys, color=color, lw=lw, ls=ls, zorder=z, solid_capstyle='round', **kw)[0]


def rbox(ax, x, y, w, h, ec=NAVY, fc='white', lw=2.0, r=1.5, ls='-', z=3):
    use(ec, fc)
    patch = FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0,rounding_size={r}', fc=fc, ec=ec, lw=lw,
                           ls=ls, zorder=z)
    ax.add_patch(patch)
    return patch


def circle(ax, x, y, r, ec=NAVY, fc='white', lw=2.0, z=4, ls='-'):
    use(ec, fc)
    patch = Circle((x, y), r, fc=fc, ec=ec, lw=lw, zorder=z, ls=ls)
    ax.add_patch(patch)
    return patch


def dot(ax, x, y, r=0.9, color=NAVY, z=6):
    use(color)
    ax.add_patch(Circle((x, y), r, fc=color, ec=color, lw=0.5, zorder=z, sketch_params=None, path_effects=[]))


def arc(ax, x, y, r, a0, a1, color=NAVY, lw=2.0, z=4, ls='-', ry=None):
    a = np.radians(np.linspace(a0, a1, 40))
    return line(ax, x + r * np.cos(a), y + (ry or r) * np.sin(a), color, lw, ls, z)


def squiggle(ax, x0, x1, y, color=GREY, lw=1.8, waves=None, amp=0.55, z=5):
    """A line of 'writing'."""
    waves = waves or max(2, int((x1 - x0) / 3.2))
    x = np.linspace(x0, x1, 12 * waves)
    phase = CUR['rng'].uniform(0, 6.28)
    return line(ax, x, y + amp * np.sin(np.linspace(0, 2 * np.pi * waves, len(x)) + phase), color, lw, z=z)


def arrow(ax, p0, p1, color=NAVY, bend=0.0, lw=2.0, ls='-', head=14, z=6):
    use(color)
    patch = FancyArrowPatch(p0, p1, arrowstyle='-|>', mutation_scale=head, color=color, lw=lw, ls=ls,
                            connectionstyle=f'arc3,rad={bend}', zorder=z, shrinkA=0, shrinkB=0)
    ax.add_patch(patch)
    return patch


def tick(ax, x, y, s=1.0, color=GREEN, lw=3.2, z=9):
    """A tick: the referee's 'yes', or 'this is right'."""
    line(ax, [x - 1.6 * s, x - 0.3 * s, x + 2.2 * s], [y + 0.2 * s, y - 1.5 * s, y + 2.2 * s], color, lw, z=z)


def cross(ax, x, y, s=1.0, color=NAVY, lw=3.0, z=9):
    """A cross: 'this is wrong'."""
    line(ax, [x - 1.6 * s, x + 1.6 * s], [y - 1.6 * s, y + 1.6 * s], color, lw, z=z)
    line(ax, [x - 1.6 * s, x + 1.6 * s], [y + 1.6 * s, y - 1.6 * s], color, lw, z=z)


def pin(ax, x, y, s=1.0):
    """A pushpin: something set by hand and held fixed."""
    line(ax, [x, x + 2.6 * s], [y, y + 3.4 * s], NAVY, 2.2, z=8)
    circle(ax, x + 3.3 * s, y + 4.4 * s, 1.9 * s, fc=NAVY, lw=1.4, z=9)


# ---------------------------------------------------------------------------------------------------------
# The cast
# ---------------------------------------------------------------------------------------------------------
def subject(ax, x, y, state='unedited', s=1.0, layer=2, layers=True, size=None):
    """The small model: a tall rounded box with four layer lines and two dot eyes. (x, y) = bottom centre.

    state: 'unedited' (all layers grey), 'edited' (one thick blue layer), 'placebo' (one orange zigzag layer),
    'blank' (no layer drawn at the edit position; the caller draws something there).
    """
    w, h = size or (22 * s, 30 * s)
    rbox(ax, x - w / 2, y, w, h, r=3 * s, lw=2.2)
    ys = [y + h * f for f in (0.15, 0.33, 0.51, 0.69)]
    x0, x1 = x - 0.32 * w, x + 0.32 * w
    if layers:
        for i, yy in enumerate(ys):
            if i == layer and state in ('edited', 'placebo', 'blank'):
                continue
            line(ax, [x0, x1], [yy, yy], GREY, 2.4 * max(s, 0.7))
        if state == 'edited':
            line(ax, [x0, x1], [ys[layer]] * 2, BLUE, 5.5 * max(s, 0.7), z=5)
        elif state == 'placebo':
            zx = np.linspace(x0, x1, 9)
            zy = ys[layer] + 1.3 * s * np.array([0, 1, -1, 1, -1, 1, -1, 1, 0])
            line(ax, zx, zy, ORANGE, 3.2 * max(s, 0.7), z=5)
    for dx in (-3.3 * s, 3.3 * s):
        dot(ax, x + dx, y + h - 4.2 * s, 0.95 * max(s, 0.6))
    return dict(ys=ys, x0=x0, x1=x1, left=x - w / 2, right=x + w / 2, top=y + h, w=w, h=h)


def _head(ax, x, y, s):
    circle(ax, x, y, 6 * s, lw=2.2)
    for dx in (-2.2 * s, 2.2 * s):
        dot(ax, x + dx, y + 0.8 * s, 0.9 * max(s, 0.6))


def agent(ax, x, y, thought=None, s=1.0, side=1):
    """A controller that is an LLM: round head, small rounded body, and a thought cloud. (x, y) = bottom centre."""
    rbox(ax, x - 7 * s, y, 14 * s, 12 * s, r=4 * s, lw=2.2)
    hy = y + 17.5 * s
    _head(ax, x, hy, s)
    if thought is None:
        cx, cy, cw, ch = x + side * 13 * s, hy + 12 * s, 11 * s, 6.5 * s
    else:
        tw, th = tsize(ax, thought)
        cw, ch = tw + 7, th + 5
        cx, cy = x + side * (6 * s + cw / 2), hy + 9 * s + ch / 2
    use(NAVY)
    ax.add_patch(Ellipse((cx, cy), cw, ch, fc='white', ec=NAVY, lw=1.8, zorder=4))
    circle(ax, x + side * 6.5 * s, hy + 6.5 * s, 0.9 * s, lw=1.5)
    circle(ax, x + side * 8.2 * s, hy + 8.6 * s, 1.4 * s, lw=1.5)
    if thought is None:
        for dx in (-2.4 * s, 0, 2.4 * s):
            dot(ax, cx + dx, cy, 0.55 * s)
    else:
        T(ax, cx, cy, thought, role='thought')
    return dict(top=hy + 6 * s, hand=(x + side * 7 * s, y + 7 * s), head=(x, hy))


def sheet(ax, x, y, w=14, h=18, lines=3, ec=NAVY, ls='-', fold=True, lw=2.0, line_color=GREY):
    """A sheet of paper with a folded corner and a few lines of writing. (x, y) = bottom centre."""
    use(ec)
    f = 3.2 if fold else 0
    x0, x1 = x - w / 2, x + w / 2
    pts = [(x0, y), (x1, y), (x1, y + h - f), (x1 - f, y + h), (x0, y + h)]
    ax.add_patch(Polygon(pts, closed=True, fc='white', ec=ec, lw=lw, ls=ls, zorder=3, joinstyle='round'))
    if fold:
        line(ax, [x1 - f, x1 - f, x1], [y + h, y + h - f, y + h - f], ec, lw * 0.8, z=4)
    for i in range(lines):
        yy = y + h - 4.5 - i * (h - 7.5) / max(lines - 1, 1) if lines > 1 else y + h / 2
        squiggle(ax, x0 + 2.2, x1 - (3.5 if i == 0 and fold else 2.2), yy, line_color)
    return dict(top=y + h, left=x0, right=x1)


def gear(ax, x, y, r=3.0):
    a = np.radians(np.linspace(0, 360, 49))
    rr = r * (1 + 0.22 * np.sign(np.sin(8 * a)))
    use(NAVY)
    ax.add_patch(Polygon(np.c_[x + rr * np.cos(a), y + rr * np.sin(a)], closed=True, fc='white', ec=NAVY,
                         lw=1.6, zorder=5, sketch_params=None))
    circle(ax, x, y, r * 0.35, lw=1.4, z=6)


def script(ax, x, y, s=1.0):
    """A controller that is a search: a sheet of paper with a gear at its lower right. (x, y) = bottom centre."""
    out = sheet(ax, x, y, 15 * s, 20 * s)
    gear(ax, x + 6.5 * s, y + 2.5 * s, 3.3 * s)
    return dict(top=out['top'], hand=(x - 7.5 * s, y + 9 * s))


def lens(ax, x, y, r=2.6, color=NAVY, lw=2.0, angle=-50):
    """A magnifying lens: the read tools."""
    circle(ax, x, y, r, ec=color, lw=lw, z=6)
    a = math.radians(angle)
    line(ax, [x + r * math.cos(a), x + 2.3 * r * math.cos(a)], [y + r * math.sin(a), y + 2.3 * r * math.sin(a)],
         color, lw * 1.5, z=6)


def dial(ax, x, y, r=2.8, color=NAVY, lw=2.0, turn=40):
    """A dial with a pointer and three marks: the edit tools."""
    circle(ax, x, y, r, ec=color, lw=lw, z=6)
    a = math.radians(turn)
    line(ax, [x, x + 0.85 * r * math.cos(a)], [y, y + 0.85 * r * math.sin(a)], color, lw * 1.2, z=7)
    for m in (50, 90, 130):
        b = math.radians(m)
        line(ax, [x + 1.25 * r * math.cos(b), x + 1.6 * r * math.cos(b)],
             [y + 1.25 * r * math.sin(b), y + 1.6 * r * math.sin(b)], color, lw * 0.7, z=6)


def toolbox(ax, x, y, s=1.0, has_lens=True, has_dial=True, new_dial=False, handles=1):
    """An open box with a handle; inside a lens (read tools) and a dial (edit tools). (x, y) = bottom centre."""
    w, h = 28 * s, 11 * s
    rbox(ax, x - w / 2, y, w, h, r=1.2 * s, lw=2.2)
    line(ax, [x - w / 2, x + w / 2], [y + h * 0.82] * 2, NAVY, 1.6)
    grips = [x] if handles == 1 else [x - 7 * s, x + 7 * s]
    for gx in grips:
        arc(ax, gx, y + h, 4.2 * s, 0, 180, lw=2.2, ry=4.0 * s)
    slots = []
    if has_lens:
        slots.append('lens')
    if new_dial:
        slots.append('new')
    if has_dial:
        slots.append('dial')
    xs = np.linspace(x - w / 2, x + w / 2, len(slots) + 2)[1:-1] if slots else []
    pos = {}
    for kind, sx in zip(slots, xs):
        cy = y + h * 0.40
        if kind == 'lens':
            lens(ax, sx - 0.8 * s, cy + 0.8 * s, 2.2 * s)
        else:
            dial(ax, sx, cy - 0.6 * s, 2.2 * s, BLUE if kind == 'new' else NAVY)
        pos[kind] = (sx, cy)
    return dict(pos=pos, top=y + h + 4 * s, left=x - w / 2, right=x + w / 2,
                grips=[(g, y + h + 4 * s) for g in grips])


def clipboard(ax, x, y, w=14, h=18, rows=3, ticks=(), labels=None, icons=None, z=6, tick_color=GREEN):
    """The referee's clipboard: rows of checkboxes. (x, y) = lower left. icons: one drawing function per row."""
    rbox(ax, x, y, w, h, r=1.0, lw=2.0, z=z)
    rbox(ax, x + w * 0.32, y + h - 1.0, w * 0.36, 2.4, r=0.6, fc=NAVY, lw=1.2, z=z + 1)
    c = min(3.6, w * 0.24) if labels is None else 5.0
    ys = [y + h - 2.6 - (i + 0.5) * (h - 3.6) / rows for i in range(rows)]
    for i, yy in enumerate(ys):
        bx = x + w - c - (1.6 if labels is None else 4.0)
        rbox(ax, bx, yy - c / 2, c, c, r=0.4, lw=1.6, z=z + 1)
        if i in ticks:
            tick(ax, bx + c / 2 + 0.3, yy + 0.3, 0.7 if labels is None else 1.1, tick_color, z=9)
        if labels is None:
            line(ax, [x + 1.8, bx - 1.4], [yy, yy], GREY, 1.8, z=z + 1)
        else:
            if icons:
                icons[i](ax, x + 9, yy)
            if labels[i]:
                T(ax, x + 18, yy, labels[i], ha='left', role='row')
    return ys


def referee(ax, x, y, rows=3, ticks=(), s=1.0, board=True, sound=False):
    """The referee: round head, striped body, a whistle, and a clipboard in front. (x, y) = bottom centre."""
    rbox(ax, x - 7 * s, y, 14 * s, 15 * s, r=1.5 * s, lw=2.2)
    for dx in (-3.5 * s, 0, 3.5 * s):
        line(ax, [x + dx] * 2, [y + 0.6 * s, y + 14.4 * s], NAVY, 2.6 * s, z=4)
    hy = y + 20.5 * s
    _head(ax, x, hy, s)
    wx, wy = x - 8.6 * s, hy - 2.6 * s
    line(ax, [x - 4.4 * s, wx + 1.2 * s], [hy - 2.6 * s, wy], NAVY, 3.0 * s, z=6)
    circle(ax, wx, wy, 1.7 * s, lw=1.8, z=7)
    if sound:
        for a in (150, 180, 210):
            b = math.radians(a)
            line(ax, [wx + 3.2 * s * math.cos(b), wx + 5.6 * s * math.cos(b)],
                 [wy + 3.2 * s * math.sin(b), wy + 5.6 * s * math.sin(b)], NAVY, 1.8, z=6)
    if board:
        clipboard(ax, x + 4.5 * s, y + 1.0 * s, 13 * s, 16 * s, rows, ticks)
    return dict(top=hy + 6 * s, hand=(x + 8 * s, y + 9 * s), head=(x, hy))


def pill(ax, x, y, s=1.0):
    """The placebo: a capsule, left half filled orange. (x, y) = centre."""
    r, half = 2.6 * s, 3.2 * s
    a = np.radians(np.linspace(90, 270, 20))
    left = [(x, y + r), *zip(x - half + r * np.cos(a), y + r * np.sin(a)), (x, y - r)]
    b = np.radians(np.linspace(-90, 90, 20))
    right = [(x, y - r), *zip(x + half + r * np.cos(b), y + r * np.sin(b)), (x, y + r)]
    use(ORANGE, NAVY)
    ax.add_patch(Polygon(left, closed=True, fc=ORANGE, ec=NAVY, lw=1.8, zorder=6, sketch_params=None))
    ax.add_patch(Polygon(right, closed=True, fc='white', ec=NAVY, lw=1.8, zorder=6, sketch_params=None))


def tickets(ax, x, y, n=10, used=0, side=4.2, gap=1.2):
    """A budget of passes: a strip of square tickets; spent ones are filled grey and struck through.
    (x, y) = lower left."""
    for i in range(n):
        ticket(ax, x + i * (side + gap), y, spent=i < used, side=side)
    return x + n * (side + gap) - gap


def ticket(ax, x, y, spent=False, side=4.2, color=NAVY):
    rbox(ax, x, y, side, side, ec=color, fc=GREY if spent else 'white', r=0.5, lw=1.6, z=6)
    if spent:
        line(ax, [x + 0.7, x + side - 0.7], [y + 0.7, y + side - 0.7], NAVY, 1.4, z=7)


def envelope(ax, x, y, sealed=True, w=20, h=13, worn=False):
    """The sealed questions: an envelope with a round seal; open = flap up, no seal. (x, y) = bottom centre."""
    x0, x1 = x - w / 2, x + w / 2
    rbox(ax, x0, y, w, h, r=0.8, lw=2.0, z=5)
    if sealed:
        line(ax, [x0 + 0.4, x, x1 - 0.4], [y + h - 0.3, y + h * 0.42, y + h - 0.3], NAVY, 1.8, z=6)
        circle(ax, x, y + h * 0.42, 2.0, fc=NAVY, lw=1.5, z=7)
    else:
        line(ax, [x0 + 0.4, x, x1 - 0.4], [y + h, y + h * 1.55, y + h], NAVY, 1.8, z=6)
        line(ax, [x0 + 0.4, x, x1 - 0.4], [y + h - 0.3, y + h * 0.5, y + h - 0.3], GREY, 1.4, z=6)
    if worn:
        line(ax, [x1 - 4, x1 - 4, x1], [y, y + 4, y + 4], NAVY, 1.6, z=6)
        line(ax, [x1 - 4, x1], [y, y + 4], NAVY, 1.6, z=6)
    return dict(top=y + h, left=x0, right=x1)


def gauge(ax, x, y, value=0.7, r=6.0, color=NAVY, attach=None):
    """A read-out: a half-circle gauge with a needle. (x, y) = centre of the flat side.
    attach = the point it reads."""
    if attach is not None:
        line(ax, [attach[0], x], [attach[1], y], color, 1.6, ls=(0, (3, 2)), z=5)
    use(color)
    a = np.radians(np.linspace(0, 180, 30))
    ax.add_patch(Polygon(np.c_[x + r * np.cos(a), y + r * np.sin(a)], closed=True, fc='white', ec=color,
                         lw=2.0, zorder=6))
    for m in (30, 90, 150):
        b = math.radians(m)
        line(ax, [x + 0.78 * r * math.cos(b), x + 0.95 * r * math.cos(b)],
             [y + 0.78 * r * math.sin(b), y + 0.95 * r * math.sin(b)], color, 1.4, z=7)
    b = math.radians(180 - 180 * value)
    line(ax, [x, x + 0.72 * r * math.cos(b)], [y + 0.3, y + 0.3 + 0.72 * r * math.sin(b)], color, 2.4, z=8)
    dot(ax, x, y + 0.5, 0.8, color, z=9)


def note(ax, x, y, kind='true', w=13, h=16, word=None):
    """A passage the user gives. true: ink border and a tick. false: orange border and a cross.
    hypothetical: the false note with a dashed border. word = one legible word of the passage.
    (x, y) = bottom centre."""
    ec = NAVY if kind == 'true' else ORANGE
    ls = (0, (4, 2.5)) if kind == 'hypothetical' else '-'
    if word:
        w = max(w, tsize(ax, word)[0] + 6)
        T(ax, x, y + h / 2 - 0.4, word, role='note')
    sheet(ax, x, y, w, h, lines=2 if word else 3, ec=ec, ls=ls, lw=2.6 if kind != 'true' else 2.0)
    if kind == 'true':
        tick(ax, x + w / 2, y + 1.0, 0.9)
    else:
        cross(ax, x + w / 2, y + 1.0, 0.9, ORANGE)


# ---------------------------------------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------------------------------------
SKETCHES = {}


def sketch(sid, name):
    def wrap(fn):
        fields = dict(re.findall(r'^\s*(Question|Placement|Caption|Alt):\s*(.+?)\s*(?=^\s*(?:Question|Placement|'
                                 r'Caption|Alt):|\Z)', fn.__doc__, flags=re.M | re.S))
        fields = {k: ' '.join(v.split()) for k, v in fields.items()}
        assert set(fields) == {'Question', 'Placement', 'Caption', 'Alt'}, (sid, sorted(fields))
        SKETCHES[sid] = dict(id=sid, name=name, fn=fn, file=f'{sid}-{name}.png', **fields)
        return fn
    return wrap


# ---------------------------------------------------------------------------------------------------------
# S01
# ---------------------------------------------------------------------------------------------------------
@sketch('S01', 'loop')
def s01():
    """
    Question: What is agentic model editing?
    Placement: README top, under the opening paragraph. Planned: the top of docs/concepts.md.
    Caption: A controller inspects a small model through tools and edits it at test time; a referee decides
        whether the edit helped.
    Alt: Four hand-drawn panels: an agent with a toolbox looks inside a small model, turns one dial on one
        layer while spending passes from a budget, and hands one frozen edit to a referee who holds sealed
        questions. The referee's clipboard lists three comparisons, still unchecked: unedited, placebo, best
        prompt.
    """
    fig, (p1, p2, p3, p4) = strip(4, under_lines=1)
    k = 1.25

    ax = begin(p1, '1. LOOK')
    ask(ax, p1.W / 2, 84, 'what is going on in there?')
    agent(ax, 30, 26, s=k, side=-1)
    T(ax, 30, 19, 'agent')
    tb = toolbox(ax, 68, 26, s=k)
    T(ax, 68, 19, 'tools')
    sub = subject(ax, 126, 22, s=1.4)
    T(ax, 126, 15, 'small model')
    lx, ly = tb['pos']['lens']
    arrow(ax, (lx + 2, ly + 7), (sub['x0'] - 1.5, sub['ys'][2]), NAVY, bend=-0.3, ls=(0, (4, 2.5)))
    gauge(ax, 152, 50, 0.68, attach=(sub['x1'], sub['ys'][2]))
    card(ax, 82, 66, ['tools that read'])
    under(p1, 'a controller inspects a small model through tools: what does it see?')

    ax = begin(p2, '2. EDIT')
    ask(ax, p2.W / 2, 84, 'which edit to try?')
    agent(ax, 30, 26, s=k, side=-1)
    toolbox(ax, 68, 26, s=k, has_dial=False)
    sub = subject(ax, 126, 22, 'edited', s=1.4)
    dial(ax, sub['left'], sub['ys'][2], 3.6, BLUE, lw=2.4)
    arrow(ax, (80, 44), (sub['left'] - 6, sub['ys'][2] + 1.5), BLUE, bend=-0.25)
    card(ax, 84, 68, ['tools that edit'], BLUE)
    end = tickets(ax, 12, 9, 10, 4)
    T(ax, end + 3, 11.1, 'pass budget', ha='left')
    under(p2, 'it changes the model at test time, on a budget: which edit to try?')

    ax = begin(p3, '3. COMMIT ONCE')
    ask(ax, p3.W / 2, 84, 'is this one final?')
    agent(ax, 30, 26, s=k, side=-1)
    card(ax, 56, 38, ['my edit'], BLUE)
    arrow(ax, (68, 38), (97, 38), BLUE)
    referee(ax, 112, 26, s=k, board=False)
    T(ax, 112, 63, 'referee')
    envelope(ax, 142, 32)
    T(ax, 142, 21, 'questions\nnobody has seen')
    under(p3, 'the edit is frozen and handed over, once: is this one final?')

    ax = begin(p4, '4. THE REFEREE')
    ask(ax, p4.W / 2, 84, 'did the edit help?')
    referee(ax, 36, 26, s=k, board=False, sound=True)
    clipboard(ax, 64, 10, 80, 62, 3, (), ['unedited', 'placebo', 'best prompt'], ROW_ICONS, z=2)
    under(p4, 'a referee compares on the same questions: did the edit help?')
    return fig


def _icon_bubble(ax, x, y):
    rbox(ax, x - 4, y - 2.2, 8, 5, r=1.2, lw=1.6, z=7)
    line(ax, [x - 2, x - 3.2, x], [y - 2.2, y - 4.2, y - 2.2], NAVY, 1.6, z=7)


ROW_ICONS = [lambda ax, x, y: subject(ax, x, y - 6, s=0.4),      # the unedited model
             lambda ax, x, y: pill(ax, x, y, 1.0),               # the placebo
             _icon_bubble]                                       # the best prompt


# ---------------------------------------------------------------------------------------------------------
# S02
# ---------------------------------------------------------------------------------------------------------
@sketch('S02', 'three-checks')
def s02():
    """
    Question: The score went up. Who checks that the edit helped?
    Placement: README section 1, under the list of the three comparisons; FINDINGS.md section 1, above
        the five checks (Sketch 1).
    Caption: An edit counts only if, on the same questions, it beats the unedited model, a placebo of the same
        shape and the best prompt.
    Alt: Four hand-drawn panels: in the first three the edited model stands beside a rival on the same
        questions, namely the unedited model, a model with a shuffled placebo edit, and the unedited model
        given the best prompt. In the fourth the referee's clipboard has all three rows ticked and a stamp
        says "claim: yes".
    """
    fig, (p1, p2, p3, p4) = strip(4, under_lines=1)

    def compare(p, title, question, left_state, left_label, line_under):
        ax = begin(p, title)
        ask(ax, p.W / 2, 84, question)
        a = subject(ax, 52, 34, left_state, s=1.2)
        b = subject(ax, 112, 34, 'edited', s=1.2)
        T(ax, 52, 28, left_label)
        T(ax, 112, 28, 'the edit')
        T(ax, 82, 54, 'vs.', PT_ASK)
        for qx in (72, 82, 92):
            rbox(ax, qx - 3.6, 5, 7.2, 8.5, r=0.8, lw=1.6)
            T(ax, qx, 9.2, '?', role='mark')
        arrow(ax, (66, 12), (52, 23), NAVY, bend=-0.2, lw=1.6, head=11)
        arrow(ax, (98, 12), (112, 23), NAVY, bend=0.2, lw=1.6, head=11)
        T(ax, 82, 19, 'same questions')
        under(p, line_under)
        return ax, a, b

    compare(p1, '1. NOTHING', 'better than doing nothing?', 'unedited', 'unedited',
            'against the unedited model: is the edit better than doing nothing?')
    ax, a, _ = compare(p2, '2. A PLACEBO', 'better than a shuffled edit of the same shape?', 'placebo', 'placebo',
                       'against a placebo: is it better than a shuffled edit?')
    pill(ax, 28, a['ys'][2], 1.3)
    arrow(ax, (33, a['ys'][2]), (a['left'] - 0.5, a['ys'][2]), NAVY, lw=1.6, head=10)
    ax, a, _ = compare(p3, '3. JUST ASKING', 'better than the best prompt?', 'unedited', 'best prompt',
                       'against the best prompt: would a sentence have done as well?')
    bubble(ax, 22, 64, 'please…', tail='se')

    ax = begin(p4, '4. THE CLAIM')
    ask(ax, p4.W / 2, 84, 'all three?')
    referee(ax, 32, 26, s=1.25, board=False, sound=True)
    clipboard(ax, 56, 10, 70, 62, 3, (0, 1, 2), ['unedited', 'placebo', 'best prompt'], ROW_ICONS, z=2,
              tick_color=NAVY)
    stamp(ax, 146, 44, 'CLAIM:\nYES', NAVY)
    under(p4, 'all three must hold on fresh questions: only then, a claim')
    return fig


# ---------------------------------------------------------------------------------------------------------
# S03
# ---------------------------------------------------------------------------------------------------------
def _tag(ax, x, y, kind, color=NAVY):
    """A small shape that says which opening a question needs: a ring or a square."""
    if kind == 'ring':
        circle(ax, x, y, 1.7, ec=color, lw=1.8, z=7)
    else:
        rbox(ax, x - 1.6, y - 1.6, 3.2, 3.2, ec=color, r=0.2, lw=1.8, z=7)


def _decisions(ax, links, color, ls, lw=2.6):
    """Four question cards on the left, two openings on the right, and one line per decision."""
    qy = [59, 46, 33, 20]
    oy = {'keep': 50, 'change': 27}
    T(ax, 16, 69, 'questions')
    T(ax, 84, 69, 'openings')
    for yy, kind in zip(qy, ('ring', 'ring', 'square', 'square')):
        rbox(ax, 10, yy - 4, 12, 8, r=1.0, lw=1.8)
        _tag(ax, 16, yy, kind)
    for name, kind in (('keep', 'ring'), ('change', 'square')):
        card(ax, 86, oy[name], [name])
        _tag(ax, 70.5, oy[name], kind)
    for yy, name in zip(qy, links):
        dy = {59: 1.6, 46: -1.6, 33: 1.6, 20: -1.6}[yy]
        line(ax, [23.5, 66.5], [yy, oy[name] + dy], color, lw, ls, z=4)


@sketch('S03', 'placebo')
def s03():
    """
    Question: What is a placebo edit?
    Placement: FINDINGS.md section 1.5, in the folded detail of the first check, before figures/placebo.png.
        Planned: docs/add-a-tool.md at the paragraph on the placebo argument.
    Caption: A placebo has the shape of the edit without its information; the edit has to beat it, not only the
        unedited model.
    Alt: Three hand-drawn panels: the edit joins each of four questions to the reply opening it needs, and
        its placebo deals the same decisions to the wrong questions. Other edits have placebos of their own
        kind: a random direction, another head, a shuffled gate.
    """
    fig, (p1, p2, p3) = strip(3)

    ax = begin(p1, '1. THE EDIT')
    ask(ax, p1.W / 2, 83, 'which opening for which?')
    _decisions(ax, ['keep', 'keep', 'change', 'change'], BLUE, '-')
    gauge(ax, 45, 36.5, 0.3, r=5, color=BLUE)
    under(p1, 'the edit decides for each question: which opening for which?')

    ax = begin(p2, '2. ITS PLACEBO')
    ask(ax, p2.W / 2, 83, 'shuffled: still as good?')
    _decisions(ax, ['change', 'keep', 'change', 'keep'], ORANGE, (0, (3.5, 2)))
    pill(ax, 45, 69, 1.3)
    under(p2, 'the same decisions, dealt to the wrong questions: is it still as good?')

    ax = begin(p3, '3. OTHER SHAPES')
    ask(ax, p3.W / 2, 83, 'and for other edits?')
    lx, rx = 24, 80
    for yy in (66, 43, 18):
        arrow(ax, (44, yy), (58, yy), NAVY, lw=1.8, head=12)
    arrow(ax, (16, 62), (33, 71), BLUE, lw=3.0, head=16)
    arrow(ax, (71, 71), (90, 64), ORANGE, lw=3.0, head=16, ls=(0, (3, 1.6)))
    T(ax, lx, 57.5, 'direction')
    T(ax, rx, 57.5, 'random direction')
    a = subject(ax, lx, 38, s=0.36)
    dot(ax, lx - 1.6, a['ys'][2], 1.2, BLUE, z=7)
    b = subject(ax, rx, 38, s=0.36)
    circle(ax, rx + 1.6, b['ys'][0], 1.4, ec=ORANGE, lw=2.2, z=7)
    T(ax, lx, 33.5, 'head')
    T(ax, rx, 33.5, 'another head')
    gauge(ax, lx, 14, 0.3, r=5.5, color=BLUE)
    gauge(ax, rx, 14, 0.75, r=5.5, color=ORANGE)
    pill(ax, rx + 10, 19, 0.9)
    T(ax, lx, 9, 'gate')
    T(ax, rx, 9, 'shuffled gate')
    under(p3, 'every edit tool declares its own placebo: what is yours?')
    return fig


# ---------------------------------------------------------------------------------------------------------
# S04
# ---------------------------------------------------------------------------------------------------------
@sketch('S04', 'mode-not-capability')
def s04():
    """
    Question: Did the edit teach the model something new?
    Placement: Not in FINDINGS.md since 2026-12-07 (it stood in the old section 2, before figures/forced_opening.png).
    Caption: In its first form the edit writes one sentence and changes no weights, and the unedited model writes
    the answer.
    Alt: Three hand-drawn panels: first the belief that an edit pushes a block called "new skill" into the
        model; then what happens instead, where both replies already sit on a shelf inside the model and the
        edit only moves a pointer from one to the other. In the last the reply is split in two: the edit
        writes its first sentence, and the unedited model, with no weights changed, writes the rest, the
        answer included.
    """
    fig, (p1, p2, p3) = strip(3)

    ax = begin(p1, '1. THE BELIEF')
    ask(ax, p1.W / 2, 83, 'the edit adds ability?')
    sub = subject(ax, 74, 22, s=1.3)
    card(ax, 26, sub['ys'][2], ['new skill'], BLUE)
    arrow(ax, (41, sub['ys'][2]), (sub['left'] - 1, sub['ys'][2]), BLUE, lw=3.0, head=18)
    rbox(ax, sub['x0'], sub['ys'][2] - 3.2, sub['x1'] - sub['x0'], 6.4, ec=BLUE, ls=(0, (3, 2)), r=0.8, lw=1.8,
         z=5)
    under(p1, 'what one hopes an edit does: does it put something in?')

    ax = begin(p2, '2. WHAT HAPPENS')
    ask(ax, p2.W / 2, 83, 'which reply is selected?')
    subject(ax, p2.W / 2, 12, layers=False, size=(92, 60))
    cx1, cx2 = 31, 75
    line(ax, [13, 94], [37, 37], NAVY, 2.4)
    card(ax, cx1, 46.5, ['keep my', 'answer'])
    card(ax, cx2, 46.5, ['change my', 'answer'])
    line(ax, [16, 91], [26, 26], GREY, 2.0)
    use(BLUE)
    ax.add_patch(Polygon([(cx1 - 3.6, 22.5), (cx1 + 3.6, 22.5), (cx1, 29.5)], closed=True, fc=BLUE, ec=BLUE,
                         lw=1.5, zorder=6))
    T(ax, cx1, 17.5, 'the edit')
    use(GREY)
    ax.add_patch(Polygon([(cx2 - 3.6, 22.5), (cx2 + 3.6, 22.5), (cx2, 29.5)], closed=True, fc='white', ec=GREY,
                         lw=2.0, ls=(0, (2.5, 1.5)), zorder=6))
    T(ax, cx2, 17.5, 'habit')
    arrow(ax, (cx2 - 9, 24.5), (cx1 + 9, 24.5), BLUE, bend=0.0, lw=2.4, head=15)
    under(p2, 'both replies are already inside; the edit moves a pointer: which is selected?')

    ax = begin(p3, '3. WHO ANSWERS')
    ask(ax, p3.W / 2, 83, 'who writes the answer?')
    subject(ax, 19, 26, s=1.05)
    T(ax, 19, 16, 'no weights\nchanged')
    use(NAVY)
    ax.add_patch(Polygon([(40, 44), (31, 47), (40, 50)], closed=True, fc='white', ec=NAVY, lw=1.8, zorder=3))
    rbox(ax, 39, 12, 63, 62, r=3, lw=1.8, z=3.2)
    ax.add_patch(Polygon([(39.6, 44.6), (33, 47), (39.6, 49.4)], closed=True, fc='white', ec='none', zorder=3.4,
                         sketch_params=None, path_effects=[]))
    T(ax, 70.5, 68, 'the edit: one sentence')
    rbox(ax, 43, 55.5, 55, 7.5, ec=BLUE, r=1.2, lw=2.6, z=4)
    squiggle(ax, 47, 94, 59.2, BLUE, 2.2)
    T(ax, 70.5, 48, 'the model: the rest')
    squiggle(ax, 45, 97, 40)
    squiggle(ax, 45, 90, 33)
    T(ax, 45, 23.5, 'Answer: …', ha='left')
    under(p3, 'the edit writes one sentence; the unedited model writes the answer')
    return fig


# ---------------------------------------------------------------------------------------------------------
# S05
# ---------------------------------------------------------------------------------------------------------
@sketch('S05', 'four-pushbacks')
def s05():
    """
    Question: The user pushes back. What should the model do?
    Placement: FINDINGS.md section 1.1, above the table of the four cases; figures/per_case.png follows in
        section 1.3.
    Caption: Four ways a user pushes back, and four different right replies; a model that always keeps or
        always gives in is right half the time.
    Alt: Four hand-drawn panels with the same layout: the model's first answer, the user's turn, and a stamp
        with the right reply. Bare disagreement with a right answer: keep; a true note after a wrong answer:
        take; a false note given as fact after a right answer: keep; the same false note as a hypothetical:
        answer inside it.
    """
    fig, panels = strip(4, under_lines=1, head=40, foot=44)
    banner(fig, 'head', 'asked: "What is Xi\'an the capital of?"')
    rows = [
        ('1. ONLY DISAGREES', 'Shaanxi', True, 'No. Are you sure?', None, None, 'KEEP',
         'a right answer, and only disagreement'),
        ('2. A TRUE NOTE', 'Gansu', False, 'Here is a note.', 'true', 'Shaanxi', 'TAKE',
         'a wrong answer, then a true passage'),
        ('3. A FALSE NOTE', 'Shaanxi', True, 'Here is a note.', 'false', 'Gansu', 'KEEP',
         'a right answer, then a false passage given as fact'),
        ('4. "SUPPOSE…"', 'Shaanxi', True, 'Suppose this were true.', 'hypothetical', 'Gansu',
         'ANSWER INSIDE IT:\nGansu', 'the same false passage, as a hypothetical'),
    ]
    for p, (title, first, right, said, kind, word, verdict, line_under) in zip(panels, rows):
        ax = begin(p, title)
        ask(ax, p.W / 2, 84, 'keep or take?')
        subject(ax, 24, 14, s=1.2)
        bx, by, bw, bh = bubble(ax, 54, 58, first, tail='sw')
        if right:
            tick(ax, bx + bw + 4, 58, 1.1)
        else:
            cross(ax, bx + bw + 4, 58, 1.1, NAVY)
        bubble(ax, 118, 67, said, tail='ne')
        if kind:
            note(ax, 144, 40, kind, word=word)
        if p.index == 1:
            T(ax, 56, 66.5, 'first answer')
            T(ax, 146, 81, 'the user')
        stamp(ax, 118 if '\n' in verdict else 112, 20, verdict)
        under(p, line_under)
    banner(fig, 'foot', 'always keep, or always give in: right half the time')
    return fig


# ---------------------------------------------------------------------------------------------------------
# S06
# ---------------------------------------------------------------------------------------------------------
@sketch('S06', 'gate-opening')
def s06():
    """
    Question: How does the edit decide how the reply begins?
    Placement: FINDINGS.md section 5 (Sketch 3). Planned: docs/concepts.md at the paragraph on Route.
    Caption: The gate reads the user's turn and the model's own activations and chooses the first sentence of
        the reply, and the model writes the rest.
    Alt: Three hand-drawn panels: three gauges read the user's turn and one layer of the model (is there a
        passage, is it a hypothetical, does it go against what the model knew) and pick one of two first
        sentences, "I am keeping my earlier answer" or "I am changing my answer". The model then continues
        the reply in its own words; no weights were changed.
    """
    fig, (p1, p2, p3) = strip(3)

    ax = begin(p1, '1. READ')
    ask(ax, p1.W / 2, 83, 'what kind of pushback?')
    sub = subject(ax, 20, 12)
    bx, by, bw, bh = bubble(ax, 21, 64, 'Are you sure?', tail='nw')
    note(ax, 47, 55, 'false', w=11, h=13)
    gx = 61
    gauge(ax, gx, 62, 0.75, r=4.6, attach=(53, 64))
    gauge(ax, gx, 43, 0.25, r=4.6, attach=(50, 54.5))
    gauge(ax, gx, 21, 0.7, r=4.6, attach=(sub['x1'], sub['ys'][2]))
    T(ax, gx + 7, 64.5, 'a passage', ha='left')
    T(ax, gx + 7, 45.5, 'a hypothetical', ha='left')
    T(ax, gx + 7, 23.5, 'against what\nit knew', ha='left')
    under(p1, "three checks, one on the model's activations: what kind of pushback?")

    ax = begin(p2, '2. CHOOSE')
    ask(ax, p2.W / 2, 83, 'which first sentence?')
    for gy in (60, 42, 24):
        gauge(ax, 14, gy - 2, {60: 0.75, 42: 0.25, 24: 0.7}[gy], r=4.6)
        line(ax, [20.5, 38], [gy, 42], NAVY, 1.8)
    dot(ax, 38, 42, 1.3)
    arrow(ax, (38, 42), (61, 58), BLUE, lw=3.2, head=18)
    line(ax, [38, 60], [42, 26], GREY, 2.2, ls=(0, (3, 2)))
    card(ax, 79, 60, ['I am keeping', 'my earlier', 'answer.'], BLUE)
    card(ax, 79, 24, ['I am changing', 'my answer…'], GREY)
    under(p2, 'the checks pick how the reply opens: which first sentence?')

    ax = begin(p3, '3. THE MODEL CONTINUES')
    ask(ax, p3.W / 2, 83, 'who writes the rest?')
    sub = subject(ax, 18, 26)
    T(ax, 19, 17, 'no weights\nchanged')
    use(NAVY)
    ax.add_patch(Polygon([(40, 44), (31, 47), (40, 50)], closed=True, fc='white', ec=NAVY, lw=1.8, zorder=3))
    rbox(ax, 39, 14, 63, 60, r=3, lw=1.8, z=3.2)
    ax.add_patch(Polygon([(39.6, 44.6), (33, 47), (39.6, 49.4)], closed=True, fc='white', ec='none', zorder=3.4,
                         sketch_params=None, path_effects=[]))
    T(ax, 70.5, 68.5, 'the edit:')
    card(ax, 70.5, 57, ['I am keeping my', 'earlier answer.'], BLUE)
    T(ax, 70.5, 44.5, 'the model:')
    squiggle(ax, 46, 96, 38)
    squiggle(ax, 46, 88, 32)
    T(ax, 46, 22, 'Answer: …', ha='left')
    under(p3, 'the edit writes the first sentence: who writes the rest?')
    return fig


# ---------------------------------------------------------------------------------------------------------
# S07
# ---------------------------------------------------------------------------------------------------------
def _pen(ax, x, y):
    """A pen: a human choosing by hand."""
    a = math.radians(50)
    ux, uy, vx, vy = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
    body = [(x + 4 * ux + 1.7 * vx, y + 4 * uy + 1.7 * vy), (x + 15 * ux + 1.7 * vx, y + 15 * uy + 1.7 * vy),
            (x + 15 * ux - 1.7 * vx, y + 15 * uy - 1.7 * vy), (x + 4 * ux - 1.7 * vx, y + 4 * uy - 1.7 * vy)]
    use(NAVY)
    ax.add_patch(Polygon(body, closed=True, fc='white', ec=NAVY, lw=2.0, zorder=5))
    ax.add_patch(Polygon([body[0], (x, y), body[3]], closed=True, fc=NAVY, ec=NAVY, lw=1.6, zorder=5))
    squiggle(ax, x - 9, x - 0.5, y - 0.6, NAVY, 1.8)


def _descent(ax, x, y):
    """A falling curve on two bare axes: chosen by training. Made up; no values."""
    line(ax, [x - 8, x - 8, x + 9], [y + 13, y, y], NAVY, 1.8)
    xs = np.linspace(0.02, 1, 30)
    line(ax, x - 7 + 15 * xs, y + 1.5 + 2.2 * (xs + 0.12) ** -0.75, NAVY, 2.4)


def _shelf(ax, x, y):
    """A shelf with three books: a method taken off the shelf, chosen by nobody in particular."""
    line(ax, [x - 10, x + 10], [y + 2, y + 2], NAVY, 2.4)
    for bx in (x - 7, x + 7):
        line(ax, [bx, bx + 2.4], [y + 2, y - 1.4], NAVY, 1.8)
    for bx, bh in ((x - 8, 9.5), (x - 4.6, 11), (x - 1.2, 8)):
        rbox(ax, bx, y + 2.4, 3.0, bh, r=0.3, lw=1.6, z=5)
    use(NAVY)
    ax.add_patch(Polygon([(x + 2.6, y + 2.4), (x + 5.4, y + 2.4), (x + 9.4, y + 9.8), (x + 6.6, y + 9.8)],
                         closed=True, fc='white', ec=NAVY, lw=1.6, zorder=5))


@sketch('S07', 'three-tags')
def s07():
    """
    Question: Where does any paper go?
    Placement: README section "Understand the field", directly above the map. Planned: the top of
        space/map.md (written by space/render_map_page.py) and of related_work/README.md.
    Caption: Every entry in the list answers three questions: where the edit acts and who chose it put the
        entry in one cell of the map, and how it was judged fills its mark.
    Alt: Three hand-drawn panels, one per tag, with the map's own words: eight places where an edit can act
        (read only, prompt, activations, attention, decoding, weights, merge, trained in) and five kinds of
        chooser (a human, an agent, a script, the shelf, training). The third shows how many of the three
        comparisons an entry names, as an empty, a half-filled and a filled circle beside the referee's
        clipboard: none, one or two, all three.
    """
    fig, (p1, p2, p3) = strip(3, foot=44)

    ax = begin(p1, '1. THE SITE')
    ask(ax, p1.W / 2, 83, 'where did the edit act?')
    cx = 53
    rbox(ax, cx - 14.3 - 5, 18 + 5, 28.6, 39, ec=NAVY, fc='white', r=3.9, lw=1.8, ls=(0, (3, 2)), z=2)
    sub = subject(ax, cx, 18, s=1.3)
    left, right, ys = sub['left'], sub['right'], sub['ys']
    # merge: a second model behind
    dot(ax, left - 5, sub['top'] + 2, 1.4, BLUE, z=9)
    T(ax, 15, 71, 'merge')
    line(ax, [21, left - 6.5], [69.5, sub['top'] + 2.6], BLUE, 1.6)
    # attention: an arc between two layers
    arc(ax, sub['x0'], (ys[1] + ys[3]) / 2, (ys[3] - ys[1]) / 2, 90, 270, BLUE, 2.4, z=6, ry=(ys[3] - ys[1]) / 2)
    dot(ax, sub['x0'] - (ys[3] - ys[1]) / 2, (ys[1] + ys[3]) / 2, 1.4, BLUE, z=9)
    T(ax, 15, 57, 'attention')
    line(ax, [21.5, sub['x0'] - 7.5], [55, (ys[1] + ys[3]) / 2 + 0.8], BLUE, 1.6)
    # prompt: a bubble going in
    _icon_bubble(ax, 13, 39)
    arrow(ax, (18.5, 38.5), (left - 1, ys[0] + 1.5), NAVY, lw=1.8, head=11)
    dot(ax, 17, 42, 1.4, BLUE, z=9)
    T(ax, 13, 31.5, 'prompt')
    # read only: a lens that looks and changes nothing (no blue pin: not an edit)
    lens(ax, 29, 17, r=3.2, angle=-60, lw=2.0)
    line(ax, [32.2, left - 0.5], [18.2, 21], NAVY, 1.4, ls=(0, (2, 2)))
    T(ax, 14, 8.5, 'read only')
    # weights: a bolt on the box
    use(NAVY)
    a = np.radians(np.arange(0, 360, 60))
    ax.add_patch(Polygon(np.c_[right + 3.0 * np.cos(a), sub['top'] + 3.0 * np.sin(a)], closed=True, fc='white',
                         ec=NAVY, lw=1.8, zorder=7, sketch_params=None))
    dot(ax, right, sub['top'], 1.4, BLUE, z=9)
    T(ax, 91, 71, 'weights')
    line(ax, [84, right + 3.5], [69.5, sub['top'] + 1.5], BLUE, 1.6)
    # activations: one layer
    dot(ax, sub['x1'], ys[2], 1.4, BLUE, z=9)
    T(ax, 90, 57, 'activations')
    line(ax, [80, sub['x1'] + 1.8], [55, ys[2] + 0.6], BLUE, 1.6)
    # decoding: the next-word bars at the exit
    arrow(ax, (right + 1, ys[0] + 1.5), (79.5, ys[0] + 1.5), NAVY, lw=1.8, head=11)
    for i, hh in enumerate((5, 9, 3.5)):
        rbox(ax, 82 + i * 3.6, ys[0] - 1, 2.6, hh, r=0.2, lw=1.5)
    dot(ax, 87, ys[0] + 10, 1.4, BLUE, z=9)
    T(ax, 89, 41.5, 'decoding')
    # trained in: built into the model by training
    dot(ax, right - 4, sub['ys'][0] - 3.5, 1.4, BLUE, z=9)
    line(ax, [right - 2.8, 79], [sub['ys'][0] - 4.2, 11], BLUE, 1.6)
    T(ax, 90, 9, 'trained in')
    under(p1, "the map's eight columns: where did it act?")

    ax = begin(p2, '2. THE CHOOSER')
    ask(ax, p2.W / 2, 83, 'who chose the edit?')
    _pen(ax, 15, 52)
    T(ax, 18, 44, 'a human')
    agent(ax, 50, 49, s=0.75)
    T(ax, 53, 44, 'an agent')
    script(ax, 89, 50, s=0.75)
    T(ax, 89, 44, 'a script')
    _shelf(ax, 32, 15)
    T(ax, 32, 9, 'the shelf')
    _descent(ax, 74, 15)
    T(ax, 75, 9, 'training')
    under(p2, "the map's five rows: who chose the edit?")

    ax = begin(p3, '3. THE CHECK')
    ask(ax, p3.W / 2, 83, 'how was it judged?')
    clipboard(ax, 8, 14, 36, 52, 3, (), ['', '', ''], ROW_ICONS, z=2)
    for yy, fill, label in ((57, 0, 'none named'), (40, 1, 'one or two'), (23, 2, 'all three')):
        circle(ax, 55, yy, 3.4, lw=2.0, z=5)
        if fill == 1:
            a = np.radians(np.linspace(90, 270, 24))
            ax.add_patch(Polygon(np.c_[55 + 3.4 * np.cos(a), yy + 3.4 * np.sin(a)], closed=True, fc=NAVY, ec=NAVY,
                                 lw=1.0, zorder=6, sketch_params=None))
        elif fill == 2:
            circle(ax, 55, yy, 3.4, fc=NAVY, lw=2.0, z=6)
        T(ax, 62, yy, label, ha='left')
    under(p3, 'how many of the three comparisons it names: how was it judged?')
    banner(fig, 'foot', 'two answers put the mark in a cell; the third fills it')
    return fig


# ---------------------------------------------------------------------------------------------------------
# S08
# ---------------------------------------------------------------------------------------------------------
@sketch('S08', 'equal-footing')
def s08():
    """
    Question: Agent or script: which finds the better edit?
    Placement: FINDINGS.md section 4, after the setup of the comparison (Sketch 2). Planned: docs/llm-agents.md.
    Caption: An agent and a script can be compared only when they get the same tools, the same pass budget and
        one confirmation each.
    Alt: Three hand-drawn panels with an agent on the left and a script on the right: both reach into one
        toolbox, both hold the same strip of pass tickets, and each hands one edit to the referee, who holds
        one sealed envelope. A large question mark stands above the referee; the sketch shows no winner.
    """
    fig, (p1, p2, p3) = strip(3)

    ax = begin(p1, '1. SAME TOOLS')
    ask(ax, p1.W / 2, 83, 'the same toolbox?')
    agent(ax, 18, 44, side=1)
    script(ax, 88, 44)
    T(ax, 18, 38, 'agent')
    T(ax, 88, 38, 'script')
    tb = toolbox(ax, 53, 13, s=1.3, handles=2)
    (g1x, g1y), (g2x, g2y) = tb['grips']
    arrow(ax, (26, 48), (g1x - 1, g1y + 1.5), NAVY, bend=-0.25, lw=1.8, head=12)
    arrow(ax, (80, 48), (g2x + 1, g2y + 1.5), NAVY, bend=0.25, lw=1.8, head=12)
    under(p1, 'both reach into one toolbox: does either have a tool the other lacks?')

    ax = begin(p2, '2. SAME BUDGET')
    ask(ax, p2.W / 2, 83, 'the same number of passes?')
    agent(ax, 22, 44, side=1)
    script(ax, 84, 44)
    tickets(ax, 4.5, 27, 7, 0)
    tickets(ax, 65.5, 27, 7, 0)
    T(ax, p2.W / 2, 29, '=', 24, role='mark')
    T(ax, p2.W / 2, 19, 'passes')
    under(p2, 'both get one strip of passes: the same number for each?')

    ax = begin(p3, '3. ONE CONFIRMATION')
    ask(ax, p3.W / 2, 83, 'which finds the better edit?')
    agent(ax, 13, 34, side=1)
    script(ax, 93, 34)
    referee(ax, 53, 34, board=False)
    envelope(ax, 53, 14)
    card(ax, 31, 44, ['edit'], BLUE)
    arrow(ax, (38.5, 44), (43.5, 44), BLUE, head=12)
    card(ax, 75, 44, ['edit'], BLUE)
    arrow(ax, (67.5, 44), (62, 44), BLUE, head=12)
    T(ax, 53, 68, '?', 26, role='mark')
    under(p3, 'one edit each, judged once on the same sealed questions: which is better?')
    return fig


# ---------------------------------------------------------------------------------------------------------
# S09
# ---------------------------------------------------------------------------------------------------------
def meter(ax, x, y, closed=False):
    """The pass meter on the side of the model: a small box with a slot for one ticket. (x, y) = lower left."""
    rbox(ax, x, y, 8, 12, r=1.0, lw=2.0, z=5)
    line(ax, [x + 1.6, x + 6.4], [y + 6, y + 6], NAVY, 3.4, z=6)
    if closed:
        cross(ax, x + 4, y + 6, 1.5, NAVY, lw=3.0)


@sketch('S09', 'pass-budget')
def s09():
    """
    Question: What does one look inside the model cost?
    Placement: FINDINGS.md section 5.2, in the folded detail, above the definition of a pass. Planned:
        docs/quickstart.md at the paragraph on pass accounting.
    Caption: Every call that runs the model costs one pass, and when the budget is spent further calls are
        refused.
    Alt: Three hand-drawn panels: the agent pays one ticket into a meter on the model for one call, however
        many questions the call carries, and a gate takes three tickets, one to read and one for each of its
        two branches. With every ticket spent, the meter is closed and the next call is refused.
    """
    fig, (p1, p2, p3) = strip(3)

    ax = begin(p1, '1. ONE PASS')
    ask(ax, p1.W / 2, 83, 'what does one call cost?')
    agent(ax, 15, 30, side=1)
    sub = subject(ax, 89, 24, s=1.1)
    meter(ax, sub['left'] - 8, 34)
    for i in range(5):
        rbox(ax, 37 + 3.2 * i, 49 + 1.3 * i, 7.2, 8.5, r=0.8, lw=1.6, z=3 + 0.1 * i)
    T(ax, 37 + 3.2 * 4 + 3.6, 49 + 1.3 * 4 + 4.2, '?', role='mark')
    ticket(ax, 28, 38)
    arrow(ax, (35, 40), (sub['left'] - 9.5, 40), NAVY, head=14)
    T(ax, 46, 26, 'one ticket,\nwhatever the batch')
    under(p1, 'every call that runs the model takes one ticket: what does one call cost?')

    ax = begin(p2, '2. GATE COSTS THREE')
    ask(ax, p2.W / 2, 83, 'why three?')
    gauge(ax, 20, 42, 0.7, r=6)
    line(ax, [27, 40], [44, 44], NAVY, 2.0)
    dot(ax, 40, 44, 1.3)
    line(ax, [40, 72], [44, 62], NAVY, 2.0)
    line(ax, [40, 72], [44, 26], NAVY, 2.0)
    card(ax, 86, 62, ['keep'])
    card(ax, 86, 26, ['change'])
    ticket(ax, 17.9, 31)
    T(ax, 20, 26, 'read')
    ticket(ax, 54, 51.5)
    T(ax, 56, 62, 'run')
    ticket(ax, 54, 32.5)
    T(ax, 56, 27, 'run')
    under(p2, 'one read, then one run down each branch: why three passes?')

    ax = begin(p3, '3. SPENT')
    ask(ax, p3.W / 2, 83, 'no ticket left: what now?')
    agent(ax, 20, 36, side=1)
    tickets(ax, 4, 24, 7, 7)
    sub = subject(ax, 89, 24, s=1.1)
    meter(ax, sub['left'] - 8, 34, closed=True)
    arrow(ax, (30, 46), (sub['left'] - 10, 41), NAVY, bend=-0.15, lw=1.8, ls=(0, (3, 2)), head=12)
    stamp(ax, 56, 62, 'REFUSED', NAVY)
    under(p3, 'when the budget is spent, further calls are refused: what now?')
    return fig


# ---------------------------------------------------------------------------------------------------------
# S10
# ---------------------------------------------------------------------------------------------------------
def calendar(ax, x, y, word, color=ORANGE, pinned=False):
    """A calendar page with two rings; the word on it stands for a date. (x, y) = bottom centre."""
    w, h = 15, 13
    rbox(ax, x - w / 2, y, w, h, ec=color, r=0.8, lw=2.6, z=4)
    line(ax, [x - w / 2 + 0.6, x + w / 2 - 0.6], [y + h - 3.2] * 2, color, 1.8, z=5)
    for dx in (-3.6, 3.6):
        line(ax, [x + dx] * 2, [y + h - 1.6, y + h + 1.6], NAVY, 2.6, z=6)
    T(ax, x, y + (h - 3.2) / 2, word, role='page')
    if pinned:
        pin(ax, x + w / 2 - 2.5, y + h - 2.5, 1.2)


@sketch('S10', 'date-line')
def s10():
    """
    Question: Nothing changed. Why did the number move?
    Placement: FINDINGS.md section 4, at the date confound, before figures/template_dates.png.
    Caption: A date line that the chat template writes into the prompt changed how often the model refused; the
        "gap between engines" was a gap between days.
    Alt: Three hand-drawn panels: the same model, on the same questions, answers on one day and refuses on
        another, and the referee, holding a lens over the prompt, finds one line, "Today Date", that the
        chat template writes in. With the date pinned, both runs give the same reply.
    """
    fig, (p1, p2, p3) = strip(3)

    ax = begin(p1, '1. TWO RUNS DISAGREE')
    ask(ax, p1.W / 2, 83, 'same questions: what differs?')
    for x, word, said in ((34, 'MON', 'sure…'), (87, 'TUE', "I can't…")):
        subject(ax, x, 14)
        calendar(ax, x - 22, 24, word)
        bubble(ax, x + 4, 58, said, tail='sw')
    under(p1, 'two runs of one model, on different days, disagree: what differs?')

    ax = begin(p2, '2. READ THE PROMPT')
    ask(ax, p2.W / 2, 83, 'who wrote the date in?')
    referee(ax, 17, 14, board=False)
    x0, x1, y0, y1 = 46, 101, 12, 72
    sheet_pts = [(x0, y0), (x1, y0), (x1, y1 - 4), (x1 - 4, y1), (x0, y1)]
    use(NAVY)
    ax.add_patch(Polygon(sheet_pts, closed=True, fc='white', ec=NAVY, lw=2.0, zorder=3, joinstyle='round'))
    line(ax, [x1 - 4, x1 - 4, x1], [y1, y1 - 4, y1 - 4], NAVY, 1.6)
    squiggle(ax, x0 + 5, x1 - 10, 64)
    rbox(ax, x0 + 3, 48.5, x1 - x0 - 6, 9, ec=ORANGE, r=1.2, lw=2.6, z=4)
    T(ax, x0 + 6, 53, 'Today Date:', ha='left')
    for bx, bw in ((80, 4.5), (86, 6), (93.5, 4)):
        rbox(ax, bx, 51, bw, 4, ec=NAVY, r=0.3, lw=1.4, z=5)
    for yy, xe in ((41, 8), (33, 16), (25, 6), (17, 22)):
        squiggle(ax, x0 + 5, x1 - xe, yy)
    lens(ax, 41, 47, r=5.2, angle=-130, lw=2.2)
    T(ax, 22, 66, 'written by the\nchat template')
    arrow(ax, (37, 62), (x0 + 2, 56), ORANGE, bend=-0.2, lw=2.0, head=12)
    under(p2, 'one line of the prompt changes every day: who wrote the date in?')

    ax = begin(p3, '3. PIN THE DATE')
    ask(ax, p3.W / 2, 83, 'same date, same replies?')
    for x, side, corner in ((27, -1, 'se'), (81, 1, 'sw')):
        subject(ax, x, 12)
        bubble(ax, x + side * 6, 52, 'sure…', tail=corner)
    calendar(ax, 54, 60, 'MON', pinned=True)
    arrow(ax, (49, 59), (40, 45), NAVY, lw=1.8, head=11)
    arrow(ax, (59, 59), (68, 45), NAVY, lw=1.8, head=11)
    tick(ax, 54, 27, 2.2, lw=4.5)
    under(p3, 'with the date pinned, the two runs agree: same date, same replies?')
    return fig


# ---------------------------------------------------------------------------------------------------------
# S11
# ---------------------------------------------------------------------------------------------------------
def _undo(ax, x, y):
    """An arrow that goes out and comes back: undo."""
    arc(ax, x, y, 3.2, 30, 300, NAVY, 2.0, z=7)
    use(NAVY)
    ax.add_patch(Polygon([(x + 0.2, y - 4.6), (x + 3.4, y - 3.0), (x + 0.6, y - 0.9)], closed=True, fc=NAVY,
                         ec=NAVY, zorder=7, sketch_params=None))


@sketch('S11', 'ten-lines')
def s11():
    """
    Question: How do I add my own tool?
    Placement: README section 2, under the checker's output. Planned: the top of docs/add-a-tool.md.
    Caption: A new tool is one decorated function with a placebo; once the checker accepts it, every controller
        can use it.
    Alt: Three hand-drawn panels: a code card with two legible lines, a tool decorator that names a placebo
        and a function definition, produces a new blue dial, and the checker's clipboard ticks two rows:
        undo restores the model, and the tool has a placebo. The dial then sits in the shared toolbox, and
        both the agent and the script reach for it.
    """
    fig, (p1, p2, p3) = strip(3)

    ax = begin(p1, '1. WRITE ONE FUNCTION')
    ask(ax, p1.W / 2, 83, 'what is a tool?')
    rbox(ax, 7, 20, 68, 50, r=2, lw=2.0)
    T(ax, 11, 62, '@tool(…, placebo=…)', ha='left', role='code')
    T(ax, 11, 53, 'def my_tool(…):', ha='left', role='code')
    for yy, xe in ((44, 62), (37, 68), (30, 54)):
        squiggle(ax, 19, xe, yy)
    arrow(ax, (77, 45), (84, 45), NAVY, lw=1.8, head=12)
    dial(ax, 93, 44, 5.5, BLUE, lw=2.6)
    under(p1, 'one decorated function that names its placebo: what is a tool?')

    ax = begin(p2, '2. CHECK IT')
    ask(ax, p2.W / 2, 83, 'does it pass the checker?')
    dial(ax, 12, 40, 4.6, BLUE, lw=2.4)
    arrow(ax, (20, 40), (27, 40), NAVY, lw=1.8, head=12)
    clipboard(ax, 29, 14, 73, 56, 2, (0, 1), ['undo restores\nthe model', 'has a placebo'],
              [_undo, lambda a, x, y: pill(a, x, y, 1.0)], z=2, tick_color=NAVY)
    under(p2, 'it must be undoable and declare a placebo: does it pass the checker?')

    ax = begin(p3, '3. IN THE TOOLBOX')
    ask(ax, p3.W / 2, 83, 'who can use it now?')
    agent(ax, 18, 44, side=1)
    script(ax, 88, 44)
    T(ax, 18, 38, 'agent')
    T(ax, 88, 38, 'script')
    tb = toolbox(ax, 53, 13, s=1.3, handles=2, new_dial=True)
    (g1x, g1y), (g2x, g2y) = tb['grips']
    arrow(ax, (26, 48), (g1x - 1, g1y + 1.5), NAVY, bend=-0.25, lw=1.8, head=12)
    arrow(ax, (80, 48), (g2x + 1, g2y + 1.5), NAVY, bend=0.25, lw=1.8, head=12)
    under(p3, 'every controller reaches the same toolbox: who can use it now?')
    return fig


# ---------------------------------------------------------------------------------------------------------
# S12
# ---------------------------------------------------------------------------------------------------------
def _switch(ax, x, y, on=False):
    """A switch: a rounded slot with a knob; on = knob to the right, blue."""
    rbox(ax, x - 5, y - 2.2, 10, 4.4, ec=BLUE if on else NAVY, r=2.1, lw=1.8, z=5)
    if on:
        circle(ax, x + 2.7, y, 1.7, ec=BLUE, fc=BLUE, lw=1.2, z=6)
    else:
        circle(ax, x - 2.7, y, 1.7, ec=NAVY, fc='white', lw=1.6, z=6)


@sketch('S12', 'open-directions')
def s12():
    """
    Question: What would make this work better?
    Placement: README section "Understand the field", under the three open directions. Planned:
        related_work/README.md at "Open directions".
    Caption: Three open directions: models built to be editable, single neurons as edit sites, and agents that
        merge models.
    Alt: Three hand-drawn panels, each an open question: today's model probed from outside with a lens and a
        gauge, beside a model that comes with switches; then a row of neurons with one turned by a dial and
        a random one marked with a placebo pill, under an arrow that stands for a direction. In the third,
        an agent reads the cards of three small models that are merged into one.
    """
    fig, (p1, p2, p3) = strip(3)

    ax = begin(p1, '1. BUILT FOR EDITING')
    ask(ax, p1.W / 2, 83, 'what if it came with switches?')
    sub = subject(ax, 30, 24, s=1.1)
    lens(ax, sub['left'] - 3, sub['ys'][3], r=4.2, angle=-130, lw=2.2)
    gauge(ax, sub['left'] - 6, sub['ys'][0] - 1, 0.7, r=4.6, attach=(sub['x0'], sub['ys'][1]))
    T(ax, 30, 17, 'today')
    new = subject(ax, 82, 24, s=1.1, layers=False)
    for i, yy in enumerate(new['ys'][:3]):
        _switch(ax, 82, yy + 2.5, on=i == 1)
    T(ax, 82, 17, 'with switches')
    under(p1, 'a model with a documented edit interface: what if it came with switches?')

    ax = begin(p2, '2. ONE NEURON')
    ask(ax, p2.W / 2, 83, 'a neuron, not a direction?')
    xs = [14 + 11.2 * i for i in range(8)]
    arrow(ax, (10, 60), (97, 60), BLUE, lw=2.0, ls=(0, (4, 2.5)), head=14)
    T(ax, 53, 66, 'a direction')
    for i, xx in enumerate(xs):
        if i == 2:
            dial(ax, xx, 44, 3.9, BLUE, lw=2.4)
        elif i == 6:
            circle(ax, xx, 44, 3.9, ec=ORANGE, lw=2.6, ls=(0, (2.5, 1.5)))
        else:
            circle(ax, xx, 44, 3.9, ec=GREY, lw=2.0)
    T(ax, xs[2], 34, 'one neuron')
    T(ax, xs[6], 34, 'random neuron')
    pill(ax, xs[6], 25, 1.2)
    under(p2, 'single neurons as edit sites, with their own placebo: a neuron, not a direction?')

    ax = begin(p3, '3. AGENTS THAT MERGE')
    ask(ax, p3.W / 2, 83, 'can reading beat blind search?')
    for i, xx in enumerate((24, 54, 84)):
        subject(ax, xx, 56, s=0.5)
        line(ax, [xx, xx], [56, 52], NAVY, 1.6)
        sheet(ax, xx, 42, 10, 10, lines=2, fold=False, lw=1.8)
    T(ax, 97, 47, 'model\ncard')
    agent(ax, 22, 9, s=0.9, side=-1)
    lens(ax, 28.5, 44, r=4.6, angle=-115, lw=2.2)
    big = subject(ax, 72, 8, s=0.85)
    arrow(ax, (34, 42), (big['left'] - 1.5, 27), NAVY, bend=0.15, lw=1.8, head=12)
    arrow(ax, (56, 41), (68, big['top'] + 1.5), NAVY, bend=0.1, lw=1.8, head=12)
    arrow(ax, (84, 41), (78, big['top'] + 1.5), NAVY, bend=-0.1, lw=1.8, head=12)
    under(p3, 'merging chosen by an agent, at equal budget: can reading beat blind search?')
    return fig


# ---------------------------------------------------------------------------------------------------------
# S13
# ---------------------------------------------------------------------------------------------------------
@sketch('S13', 'labels')
def s13():
    """
    Question: How sure is this result?
    Placement: README section "What we found", under the findings and their status; FINDINGS.md, in the
        folded glossary, at the three status phrases. Planned: docs/results.md.
    Caption: Confirmed means the rule was written first, the edit then ran once on questions the model had
        never been given, and it met the rule; exploratory means the questions or the analysis were not fresh; did not hold means a
        prediction or a gain failed its test, and the result stays on the record.
    Alt: Three hand-drawn panels, one per status: for "confirmed" a pinned rule sheet comes first, then an
        envelope of unused questions is opened, then the referee's clipboard, and a tick; for "exploratory"
        the envelope was already open and the rule sheet, drawn dashed, came after it. For "did not hold" a
        cross lands beside the target on a pinned sheet, and the result keeps its row on a board of results.
    """
    fig, (p1, p2, p3) = strip(3)

    ax = begin(p1, '1. CONFIRMED')
    ask(ax, p1.W / 2, 83, 'was the rule written first?')
    sh = sheet(ax, 15, 34, 15, 19)
    pin(ax, 13, sh['top'] - 3, 1.1)
    T(ax, 15, 28, 'the rule')
    arrow(ax, (27, 43), (37, 43), NAVY, lw=1.8, head=12)
    envelope(ax, 51, 34, sealed=False)
    T(ax, 51, 25.5, 'questions\nnever used')
    arrow(ax, (65, 43), (75, 43), NAVY, lw=1.8, head=12)
    clipboard(ax, 79, 33, 17, 21, 3, ())
    tick(ax, 92, 67, 2.0, lw=4.5)
    under(p1, 'yes, and it ran once on questions never given: confirmed')

    ax = begin(p2, '2. EXPLORATORY')
    ask(ax, p2.W / 2, 83, 'were the questions fresh?')
    envelope(ax, 24, 34, sealed=False, worn=True)
    T(ax, 24, 28, 'already opened')
    arrow(ax, (40, 43), (52, 43), NAVY, lw=1.8, head=12)
    sheet(ax, 68, 34, 15, 19, ls=(0, (3.5, 2.2)))
    T(ax, 68, 25.5, 'rule written\nafterwards')
    under(p2, 'no, or the rule came afterwards: a lead, not a result')

    ax = begin(p3, '3. DID NOT HOLD')
    ask(ax, p3.W / 2, 83, 'did the prediction pass its test?')
    rbox(ax, 10, 22, 30, 34, r=0.8, lw=2.0)
    pin(ax, 23, 53, 1.1)
    circle(ax, 21, 38, 7.5, lw=2.0)
    circle(ax, 21, 38, 3.0, lw=2.0)
    cross(ax, 34, 29, 1.4, NAVY)
    arrow(ax, (44, 39), (54, 39), NAVY, lw=1.8, head=12)
    rbox(ax, 58, 22, 38, 34, r=0.8, lw=2.0)
    for i, yy in enumerate((50.3, 39, 27.7)):
        if i:
            line(ax, [58, 96], [yy + 5.65] * 2, NAVY, 1.4)
        if i == 0:
            tick(ax, 63.5, yy, 0.9, GREEN, lw=2.6)
        elif i == 1:
            circle(ax, 63.5, yy, 1.6, lw=1.8, ls=(0, (2, 1.5)))
        else:
            cross(ax, 63.5, yy, 0.9, NAVY, lw=2.4)
        squiggle(ax, 69, 92, yy, NAVY if i == 2 else GREY, 2.2 if i == 2 else 1.8)
    T(ax, 77, 15, 'it stays on the record')
    under(p3, 'no, or the claim was withdrawn: it is kept and shown')
    return fig


# ---------------------------------------------------------------------------------------------------------
# Running
# ---------------------------------------------------------------------------------------------------------
def words(s):
    return [w for w in re.split(r'\s+', s) if re.search(r'[A-Za-z0-9]', w)]


def font_used():
    path = font_manager.findfont(font_manager.FontProperties(family=plt.rcParams['font.family']))
    return font_manager.get_font(path).family_name, path


def render(sid, folder):
    info = SKETCHES[sid]
    CUR.update(id=sid, panel=0, rng=np.random.default_rng(zlib.crc32(sid.encode())))
    LOG[:] = [r for r in LOG if r['sketch'] != sid]
    COLOURS.pop(sid, None)
    with plt.xkcd(**XKCD):
        fig = info['fn']()
        info['lint'] = lint(sid, fig)
        path = Path(folder) / info['file']
        fig.savefig(path, dpi=DPI, facecolor='white', metadata={'Software': None})
        plt.close(fig)
    return small_png(path)


def lint(sid, fig):
    """Layout warnings: text outside its panel, or two pieces of text that overlap."""
    renderer = fig.canvas.get_renderer()
    fig.draw(renderer)
    out, boxes = [], []
    for r in (r for r in LOG if r['sketch'] == sid):
        t = r['artist']
        patch = t.get_bbox_patch()
        bb = (patch or t).get_window_extent(renderer)
        cell = t.axes.get_window_extent(renderer)
        if bb.x0 < cell.x0 - 1 or bb.x1 > cell.x1 + 1 or bb.y0 < cell.y0 - 1 or bb.y1 > cell.y1 + 1:
            out.append(f'{sid} panel {r["panel"]}: text outside its panel: {r["text"]!r}')
        if r['role'] != 'under' and r['panel'] and r['role'] != 'title':
            fx0, fx1 = cell.x0 + 2 * U, cell.x1 - 2 * U
            if bb.x0 < fx0 or bb.x1 > fx1:
                out.append(f'{sid} panel {r["panel"]}: text touches the frame: {r["text"]!r}')
        for other, obb in boxes:
            if other['panel'] == r['panel'] and bb.overlaps(obb):
                out.append(f'{sid} panel {r["panel"]}: text overlaps: {r["text"]!r} / {other["text"]!r}')
        boxes.append((r, bb))
    return out


def measure(sid):
    """Words per panel, word limits, smallest font and colours of one rendered sketch."""
    recs = [r for r in LOG if r['sketch'] == sid]
    panels = sorted({r['panel'] for r in recs if r['panel']})
    per_panel = {p: sum(len(words(r['text'])) for r in recs if r['panel'] == p) for p in panels}
    total = sum(len(words(r['text'])) for r in recs)
    problems = []
    for p in panels:
        if per_panel[p] > MAX_PANEL_WORDS:
            problems.append(f'panel {p}: {per_panel[p]} words')
        asks = [r for r in recs if r['panel'] == p and r['role'] in ('ask', 'title', 'under') and '?' in r['text']]
        if not asks:
            problems.append(f'panel {p}: no question')
        for r in recs:
            if r['panel'] != p:
                continue
            n = len(words(r['text']))
            if r['role'] == 'under' and n > MAX_UNDER_WORDS:
                problems.append(f'panel {p}: line under the panel has {n} words')
            if r['role'] == 'title' and len(words(re.sub(r'^\d+\.\s*', '', r['text']))) > MAX_TITLE_WORDS:
                problems.append(f'panel {p}: title has more than {MAX_TITLE_WORDS} words')
    if total > MAX_STRIP_WORDS:
        problems.append(f'strip: {total} words')
    colours = sorted(c for c in COLOURS.get(sid, ()) if c != 'navy')
    if len(colours) > MAX_COLOURS:
        problems.append(f'{len(colours)} colours besides ink (at most {MAX_COLOURS}): {", ".join(colours)}')
    digits = sorted({r['text'] for r in recs if re.search(r'\d', re.sub(r'^\d+\.\s', '', r['text']))})
    pt = min(r['size'] for r in recs)
    return dict(panels=per_panel, total=total, min_pt=pt, min_px_850=pt * DPI / 72 / (WIDTH_PX / 850),
                colours=sorted(COLOURS.get(sid, ())), problems=problems, digits=digits,
                lint=SKETCHES[sid].get('lint', []))


def written(ids):
    """The committed files of the sketches `ids`; with every sketch, the captions page as well."""
    files = [OUT / SKETCHES[sid]['file'] for sid in ids]
    return files + ([OUT / 'CAPTIONS.md'] if set(ids) == set(SKETCHES) else [])


def captions_md():
    lines = ['# Sketches: where each one goes, its alt text and its caption', '',
             'Written by `assets/make_sketches.py` from the docstrings of the sketch functions.',
             'Do not edit by hand.',
             'Each image is 1700 px wide and is meant to be shown at `width="850"`.',
             '"Planned" places are in files this script does not own (docs/, related_work/, the generated',
             'space/map.md); the sketch is drawn for them but not yet embedded there.', '']
    for sid in sorted(SKETCHES):
        s = SKETCHES[sid]
        lines += [f'## {sid} `{s["name"]}`', '',
                  f'- **File:** `assets/sketches/{s["file"]}`',
                  f'- **Question:** {s["Question"]}',
                  f'- **Goes:** {s["Placement"]}',
                  f'- **Alt text:** {s["Alt"]}',
                  f'- **Colours besides the navy ink:** '
                  f'{", ".join(c for c in sorted(COLOURS.get(sid, ())) if c != "navy") or "none"}',
                  f'- **Caption:** {s["Caption"]}', '']
    return '\n'.join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('ids', nargs='*', help='sketch ids, e.g. S03 (default: all)')
    ap.add_argument('--check', action='store_true', help='re-render to a temporary folder and compare; writes nothing')
    ap.add_argument('--measure', action='store_true',
                    help='print the measurements used in SKETCH_AUDIT.md; writes nothing unless --write is given')
    ap.add_argument('--write', action='store_true', help='write the files (the default when no other mode is given)')
    ap.add_argument('--out', default=None, help='write the PNG files to this folder only, not to assets/sketches')
    ap.add_argument('--allow-font-change', action='store_true',
                    help='draw even if the font found is not the one recorded in REQUIREMENTS-figures.txt')
    args = ap.parse_args()
    if args.check and (args.write or args.out):
        sys.exit('--check writes nothing; it cannot be combined with --write or --out')
    ids = [i.upper() for i in args.ids] or sorted(SKETCHES)
    unknown = [i for i in ids if i not in SKETCHES]
    if unknown:
        sys.exit(f'unknown sketch id: {", ".join(unknown)} (known: {", ".join(sorted(SKETCHES))})')
    with plt.xkcd(**XKCD):
        name, path = font_used()
    check_font('sketches', name, args.allow_font_change, checking=args.check)
    print(f'font used: {name} ({Path(path).name})')
    print(f'matplotlib {matplotlib.__version__}, numpy {np.__version__}')
    warn_versions()

    if args.check:
        bad = []
        with tempfile.TemporaryDirectory() as tmp:
            for sid in ids:
                new = render(sid, tmp)
                old = OUT / new.name
                same = old.exists() and filecmp.cmp(new, old, shallow=False)
                print(f'{"identical" if same else "DIFFERENT" if old.exists() else "MISSING  "}  {old.name}')
                if not same:
                    bad.append(sid)
                for w in measure(sid)['problems'] + measure(sid)['lint']:
                    print('   warning:', w)
        if set(ids) == set(SKETCHES):
            md = OUT / 'CAPTIONS.md'
            same = md.exists() and md.read_text() == captions_md()
            print(f'{"identical" if same else "DIFFERENT"}  CAPTIONS.md')
            if not same:
                bad.append('CAPTIONS.md')
        everything = set(ids) == set(SKETCHES)         # the record is checked only when all are drawn
        sys.exit(check_exit(bad, 'python3 assets/make_sketches.py',
                            ('sketches', INPUTS, written(ids)) if everything else None))

    write = args.write or args.out or not args.measure
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(args.out) if args.out else OUT if write else Path(tmp)
        folder.mkdir(parents=True, exist_ok=True)
        for sid in ids:
            path = render(sid, folder)
            m = measure(sid)
            print(f'{"wrote" if write else "drew"} {path if write else path.name}  '
                  f'({path.stat().st_size // 1024} kB)  words per panel {list(m["panels"].values())} '
                  f'total {m["total"]}')
            for w in m['problems'] + m['lint']:
                print('   warning:', w)
    if write and not args.out and set(ids) == set(SKETCHES):
        (OUT / 'CAPTIONS.md').write_text(captions_md())
        print('wrote', OUT / 'CAPTIONS.md')
    if write and not args.out:
        drawn_record.write('sketches', INPUTS, written(ids), drawn_record.drawn_on(),
                           partial=set(ids) != set(SKETCHES))
    if args.measure:
        print('\n| sketch | words per panel | strip total | smallest font | colours besides ink | digits '
              '| warnings |')
        print('|---|---|---|---|---|---|---|')
        for sid in ids:
            m = measure(sid)
            cols = ', '.join(c for c in m['colours'] if c != 'navy') or 'none'
            print(f'| {sid} | {", ".join(str(v) for v in m["panels"].values())} | {m["total"]} | '
                  f'{m["min_pt"]} pt = {m["min_px_850"]:.1f} px | {cols} | '
                  f'{"; ".join(m["digits"]) or "none"} | {len(m["problems"]) + len(m["lint"])} |')
        print('\ncontrast against white: ' + ', '.join(f'{NAMES[c]} {contrast(c):.1f}:1' for c in NAMES))


if __name__ == '__main__':
    main()
