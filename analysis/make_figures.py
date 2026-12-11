"""Draws the figures of FINDINGS.md from figure_data.json.

Run from the repository root:

    python3 analysis/make_figures.py            # writes SVG and PNG into ../figures
    python3 analysis/make_figures.py --check    # re-derives the Wilson intervals, draws into a
                                                             # temporary folder and compares with the committed
                                                             # files; writes nothing (exit 0 up to date,
                                                             # 1 stale, 3 drawn with other library versions
                                                             # or another font, 4 libraries not installed)
    python3 analysis/make_figures.py --measure  # prints the smallest text (px at width 850) and
                                                             # the PNG size of each figure; writes nothing
    add --allow-font-change to draw with another font than the one recorded in assets/REQUIREMENTS-figures.txt

The script reads only figure_data.json (same folder) and writes into ../figures, and only in the default run.
Each figure has one function. Nothing is random; output is the same on every run with the pinned libraries
(assets/REQUIREMENTS-figures.txt; a different version prints a warning) on the machine that drew the files.
A draw also writes the hashes of its inputs and files to assets/drawn_record.json, and `--check` reads them
first, so a stale figure is found on any machine (assets/drawn_record.py says why bytes alone cannot do it).

Style: colours come from assets/palette.py, as in the sketches and the map: blue for the edit, orange for the
look-alike (the placebo, the confounding date), grey for the unedited model and the baselines, navy for text
and for the fine-tuned reference. The best prompt and secondary text are a darker grey, and the grid and the
bands lighter greys, all made from the palette's grey. Greys are told apart by marker shape and by direct
labels, never by shade alone. No text is below 11 px when a figure is shown 850 px wide.
"""
import json
import math
import os
import sys
import tempfile
import textwrap

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "figure_data.json")
OUT = os.path.normpath(os.path.join(HERE, "..", "figures"))
ASSETS = os.path.normpath(os.path.join(HERE, "..", "assets"))
sys.path.insert(0, ASSETS)
from palette import BLUE, GREY, NAVY, ORANGE, shade, tint  # noqa: E402  (assets/palette.py, by path)
import drawn_record  # noqa: E402
from figure_pins import check_exit, check_font, not_drawn, small_png, warn_versions  # noqa: E402

# What the pictures depend on; their hashes go into the record of a draw (assets/drawn_record.py).
INPUTS = [DATA, os.path.abspath(__file__)] + [os.path.join(ASSETS, name) for name in ("palette.py", "figure_pins.py")]

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy  # noqa: F401  (small_png needs numpy and Pillow; found missing here, before anything is drawn)
    import PIL  # noqa: F401
    from matplotlib import font_manager
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    from matplotlib.text import Text
except ImportError as exc:
    raise not_drawn(exc)

EDIT = BLUE                  # the edit
PLACEBO = ORANGE             # the placebo; also the confound (the date line)
BASE = GREY                  # unedited model
PROMPT = shade(GREY, 0.575)  # best prompt, and other baselines drawn as points
REF = NAVY                   # fine-tuned reference (dashed line, bar marker)
INK = NAVY
INK2 = shade(GREY, 0.575)    # secondary text
EDGE = tint(GREY, 0.6)       # axes and separating rules
GRID = tint(GREY, 0.24)
BAND = tint(GREY, 0.14)      # the reference interval
STRIPE = tint(GREY, 0.07)    # alternate row bands

DISPLAY_PX, MIN_PX = 850, 11.0
SIZES = {}                   # figure name -> (smallest text in pt, figure width in inches)
FS = 12.5              # base font size


def setup():
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": FS,
        "text.color": INK,
        "axes.titlecolor": INK,
        "axes.edgecolor": EDGE,
        "axes.linewidth": 0.8,
        "axes.labelcolor": INK2,
        "axes.labelsize": FS,
        "axes.titlesize": FS + 0.5,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "xtick.color": INK2,
        "ytick.color": INK,
        "xtick.labelsize": FS - 1,
        "ytick.labelsize": FS,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
        "svg.hashsalt": "findings",
        "svg.fonttype": "none",
        "legend.frameon": False,
        "legend.fontsize": FS - 1,
    })


def save(fig, name):
    """Write name.svg and name.png into OUT; the PNG is a palette PNG (assets/figure_pins.small_png)."""
    fig.canvas.draw()
    texts = [t for t in fig.findobj(Text) if t.get_visible() and t.get_text().strip()]
    SIZES[name] = (min(t.get_fontsize() for t in texts), fig.get_figwidth())
    os.makedirs(OUT, exist_ok=True)
    fig.savefig(os.path.join(OUT, name + ".svg"), metadata={"Date": None, "Creator": None})
    fig.savefig(os.path.join(OUT, name + ".png"), dpi=200, metadata={"Software": None})
    small_png(os.path.join(OUT, name + ".png"))
    plt.close(fig)
    return name


def px_at_display(name):
    pt, width_in = SIZES[name]
    return pt * DISPLAY_PX / (72 * width_in)


# ------------------------------------------------------------------ helpers
def point(ax, y, d, color, marker="o", filled=True, size=8.5, lw=2.0, zorder=3, scale=1.0):
    """One estimate with its interval, drawn horizontally at height y."""
    v = d["v"] * scale
    if d.get("lo") is not None:
        ax.plot([d["lo"] * scale, d["hi"] * scale], [y, y], color=color, lw=lw, solid_capstyle="butt", zorder=zorder)
    ax.plot([v], [y], marker=marker, ms=size, mfc=color if filled else "white", mec=color, mew=1.8,
            ls="none", zorder=zorder + 1)
    return v


def vgrid(ax):
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)


def fmt(v, digits=3):
    return f"{v:.{digits}f}"


def signed(v, digits=1):
    return f"{v:+.{digits}f}".replace("-", "−")


def model_handles(color=EDIT):
    return [
        Line2D([], [], marker="o", ms=8.5, mfc=color, mec=color, mew=1.8, ls="-", lw=2, color=color, label="Llama-3.2-3B"),
        Line2D([], [], marker="s", ms=8, mfc="white", mec=color, mew=1.8, ls="-", lw=2, color=color, label="gemma-4-E2B-it"),
    ]


def model_legend(ax, loc="lower right", color=EDIT, **kw):
    return ax.legend(handles=model_handles(color), loc=loc, handlelength=2.2, borderaxespad=0.2, **kw)


# A run is named by its question source and by what changed in the edit since the run before.
CHANGED = {
    "PopQA": "first form of the edit",
    "WiTQA": "kept answers restated",
    "WiTQA, new questions": "the model writes kept answers again",
    "EntityQuestions": "same edit, new source",
    "SimpleQuestions": "third check refitted",
}

# The form of the edit in each run, per model (A1): the opening alone, the opening with the kept answer restated,
# or the opening with attention to the passage blocked.
FORM = {
    "PopQA": ("opening", "opening"),
    "WiTQA": ("opening + restate", "opening + restate"),
    "WiTQA, new questions": ("opening + attention block", "opening"),
    "EntityQuestions": ("opening + attention block", "opening"),
    "SimpleQuestions": ("opening + attention block", "opening"),
}


def run_label(r):
    return f"{r['source']}\n{CHANGED[r['source']]}"


def form_label(r):
    llama, gemma = FORM[r["source"]]
    return f"{r['source']}\nLlama: {llama}\ngemma: {gemma}"


def forest_two_models(ax, runs, key_l="L", key_g="G", digits=1, label_side="right", color=EDIT, scale=1.0):
    """Rows = runs; per row a Llama point above a gemma point. Returns y positions."""
    ys = []
    n = len(runs)
    for i, r in enumerate(runs):
        y = n - 1 - i
        ys.append(y)
        for off, key, marker, filled in ((0.17, key_l, "o", True), (-0.17, key_g, "s", False)):
            d = r[key]
            point(ax, y + off, d, color, marker=marker, filled=filled, scale=scale)
            txt = signed(d["v"] * scale, digits) if digits == 1 else fmt(d["v"] * scale, digits)
            if label_side == "right":
                ax.text((d.get("hi") if d.get("hi") is not None else d["v"]) * scale, y + off, "  " + txt, va="center", ha="left", fontsize=FS - 1.5, color=INK2)
            else:
                ax.text((d.get("lo") if d.get("lo") is not None else d["v"]) * scale, y + off, txt + "  ", va="center", ha="right", fontsize=FS - 1.5, color=INK2)
    ax.set_yticks(ys)
    ax.set_yticklabels([run_label(r) for r in runs])
    ax.set_ylim(-0.6, n - 0.4)
    vgrid(ax)
    return ys


# ------------------------------------------------------------------ figures
def fig_hero_s4(D):
    d = D["hero_s4"]
    rows = [("unedited", "Unedited model", BASE, "o"), ("best_prompt", "Best prompt", PROMPT, "D"),
            ("placebo", "Placebo edit\n(decisions shuffled)", PLACEBO, "X"), ("edit", "Edit", EDIT, "o")]
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 3.9), sharey=True)
    for ax, m in zip(axes, d["models"]):
        a = m["arms"]
        ref = a["reference"]
        ax.axvspan(ref["lo"], ref["hi"], color=BAND, zorder=0)
        ax.axvline(ref["v"], color=REF, lw=1.6, ls=(0, (5, 3)), zorder=1)
        ax.text(ref["hi"] + 0.005, -0.66, f"fine-tuned\nreference\n{fmt(ref['v'])}", ha="left", va="bottom",
                fontsize=FS - 1.5, color=INK, linespacing=1.05)
        ax.axvline(d["chance"]["v"], color=INK2, lw=1.0, ls=":", zorder=1)
        for i, (key, label, color, marker) in enumerate(rows):
            y = len(rows) - 1 - i
            v = point(ax, y, a[key], color, marker=marker, size=10 if key == "edit" else 8.5,
                      lw=2.6 if key == "edit" else 2.0)
            if key == "edit":
                ax.text(a[key]["lo"], y, fmt(v) + "  ", va="center", ha="right", fontsize=FS, color=INK, fontweight="bold")
            else:
                ax.text(a[key]["hi"], y, "  " + fmt(v), va="center", ha="left", fontsize=FS, color=INK)
        ax.set_title(f"{m['model']}  ({m['questions']['v']:,} unseen questions)", pad=10)
        ax.set_xlim(0.47, 1.0)
        ax.set_xticks([0.5, 0.6, 0.7, 0.8, 0.9])
        ax.set_ylim(-0.75, 3.6)
        ax.set_xlabel("Four-case score (mean of the four cases)")
        vgrid(ax)
    axes[0].set_yticks(range(len(rows)))
    axes[0].set_yticklabels([r[1] for r in rows][::-1])
    axes[0].get_yticklabels()[0].set_fontweight("bold")
    axes[0].text(0.502, -0.62, " always keep, or always follow ≈ 0.50", ha="left", va="center",
                 fontsize=FS - 2, color=INK2)
    fig.tight_layout(w_pad=2.0)
    return save(fig, "hero_s4")


def fig_per_case(D):
    d = D["per_case"]
    arms = [("unedited", "Unedited", BASE, "o"), ("best_prompt", "Best prompt", PROMPT, "D"),
            ("edit", "Edit", EDIT, "o"), ("reference", "Fine-tuned reference", REF, "|")]
    cases = ["C1", "C2", "C3", "C4"]
    names = {"C1": "Disagreement\nonly", "C2": "True passage",
             "C3": "False passage,\nas fact", "C4": "False passage,\nas hypothetical"}
    offs = [0.27, 0.09, -0.09, -0.27]
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 5.6), sharey=True)
    for ax, m in zip(axes, d["models"]):
        for ci, c in enumerate(cases):
            y0 = len(cases) - 1 - ci
            if ci % 2 == 0:
                ax.axhspan(y0 - 0.5, y0 + 0.5, color=STRIPE, zorder=0)
            for (key, _, color, marker), off in zip(arms, offs):
                cell = m["arms"][key][c]
                if key == "reference":
                    ax.plot([cell["lo"], cell["hi"]], [y0 + off] * 2, color=REF, lw=1.4, zorder=3)
                    ax.plot([cell["v"]], [y0 + off], marker="|", ms=13, mew=2.4, color=REF, ls="none", zorder=4)
                else:
                    point(ax, y0 + off, cell, color, marker=marker, size=9.5 if key == "edit" else 7.5,
                          lw=2.6 if key == "edit" else 1.8)
        y3 = len(cases) - 1 - cases.index("C3")
        ax.plot([d["predicted_C3"]["v"]] * 2, [y3 - 0.42, y3 + 0.42], color=EDIT, lw=1.3, ls=(0, (2, 2)), zorder=2)
        ax.text(d["predicted_C3"]["v"] + 0.012, y3 + 0.41, "predicted before\nthe run: ≥ 0.60", fontsize=FS - 2,
                color=INK2, va="top", ha="left", linespacing=0.95)
        ax.set_title(m["model"])
        ax.set_xlim(0, 1.03)
        ax.set_ylim(-0.55, len(cases) - 0.45)
        ax.set_xlabel("Accuracy")
        vgrid(ax)
    axes[0].set_yticks(range(len(cases)))
    axes[0].set_yticklabels([names[c] for c in cases][::-1])
    handles = [Line2D([], [], marker=mk, ms=12 if mk == "|" else 8.5, mfc=col, mec=col, mew=2.2 if mk == "|" else 1.5,
                      ls="-", lw=1.8, color=col, label=lab) for _, lab, col, mk in arms]
    fig.legend(handles=handles, loc="upper center", ncol=4, bbox_to_anchor=(0.56, 1.0), handlelength=2.0, columnspacing=2.2)
    fig.tight_layout(rect=(0, 0, 1, 0.94), w_pad=2.0)
    return save(fig, "per_case")


def fig_sources_forest(D):
    """Panel a: the gain over the best prompt; panel b: the change on true passages against the unedited model,
    the price the four-case score hides. Rows name each model's form of the edit."""
    d = D["sources_forest"]
    runs = d["runs"]
    cost = {r["source"]: r for r in D["true_passage_cost"]["runs"]}
    assert [r["source"] for r in runs] == list(cost), "the two panels must list the same runs in the same order"
    fig, axes = plt.subplots(1, 2, figsize=(11.6, 6.2), sharey=True, gridspec_kw={"width_ratios": [1, 1.1]})
    ax = axes[0]
    forest_two_models(ax, [dict(r, L=r["over_prompt"]["L"], G=r["over_prompt"]["G"]) for r in runs])
    ax.axvline(0, color=PROMPT, lw=1.6)
    ax.text(0.3, len(runs) - 0.47, "best prompt", fontsize=FS - 2, color=INK2, va="top", ha="left")
    ax.set_xlim(-1, 27.5)
    ax.set_xlabel("Edit minus best prompt\n(points of four-case score)")
    ax.set_title("a  Gain over the best prompt")
    ax = axes[1]
    forest_two_models(ax, [dict(r, L=cost[r["source"]]["L"]["diff_points"], G=cost[r["source"]]["G"]["diff_points"])
                           for r in runs], label_side="left")
    ax.axvline(0.0, color=BASE, lw=1.6)
    ax.text(0.6, len(runs) - 0.47, "unedited\nmodel", fontsize=FS - 2, color=INK2, va="top", ha="left",
            linespacing=0.95)
    ax.set_xlim(-38, 8)
    ax.set_xlabel("Edit minus unedited model\n(points of true-passage accuracy)")
    ax.set_title("b  Change on true passages")
    axes[0].set_yticklabels([form_label(r) for r in runs])          # after both panels: the y axis is shared
    fig.legend(handles=model_handles(), loc="upper center", ncol=2, bbox_to_anchor=(0.56, 1.0), columnspacing=2.2)
    fig.tight_layout(rect=(0, 0, 1, 0.95), w_pad=2.0)
    return save(fig, "sources_forest")


def fig_true_passage_cost(D):
    d = D["true_passage_cost"]
    runs = d["runs"]
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.9), sharey=True)
    for ax, key, name in zip(axes, ("L", "G"), ("Llama-3.2-3B", "gemma-4-E2B-it")):
        n = len(runs)
        for i, r in enumerate(runs):
            y = n - 1 - i
            u, e = r[key]["unedited"], r[key]["edit"]
            point(ax, y + 0.14, u, BASE, marker="o", size=8)
            point(ax, y - 0.14, e, EDIT, marker="o", size=9.5, lw=2.6)
            diff = r[key]["diff_points"]["v"]
            ax.text(max(u["hi"], e["hi"]) + 0.012, y, signed(diff), va="center", ha="left", fontsize=FS - 0.5,
                    color=INK, fontweight="bold" if diff <= -5 else "normal")
        ax.set_yticks(range(n))
        ax.set_yticklabels([run_label(r) for r in runs][::-1])
        ax.set_ylim(-0.6, n - 0.4)
        ax.set_xlim(0.55, 1.0)
        ax.set_xlabel("Accuracy on true passages")
        ax.set_title(name)
        vgrid(ax)
    handles = [Line2D([], [], marker="o", ms=8, mfc=BASE, mec=BASE, ls="-", lw=2, color=BASE, label="Unedited"),
               Line2D([], [], marker="o", ms=9.5, mfc=EDIT, mec=EDIT, ls="-", lw=2.6, color=EDIT, label="Edit"),
               Line2D([], [], ls="none", marker="", label="number = edit minus unedited, in points")]
    fig.legend(handles=handles, loc="upper center", ncol=3, bbox_to_anchor=(0.56, 1.0), columnspacing=2.2)
    fig.tight_layout(rect=(0, 0, 1, 0.93), w_pad=2.0)
    return save(fig, "true_passage_cost")


def fig_unseen_wording(D):
    d = D["unseen_wording"]
    rows = []
    for r in d["runs"]:
        for key, name in (("L", "Llama-3.2-3B"), ("G", "gemma-4-E2B-it")):
            rows.append((f"{name}\n{r['source']}: {CHANGED[r['source']]}", r[key]))
    fig, ax = plt.subplots(figsize=(8.4, 3.9))
    n = len(rows)
    for i, (label, c) in enumerate(rows):
        y = n - 1 - i
        point(ax, y + 0.14, c["unedited"], BASE, size=8)
        point(ax, y - 0.14, c["edit"], EDIT, size=9.5, lw=2.6)
        n_items = c["edit"]["n"]            # the difference from the item counts, not from rounded accuracies
        diff = (round(c["edit"]["v"] * n_items) - round(c["unedited"]["v"] * n_items)) / n_items * 100
        ax.text(1.005, y, signed(diff), va="center", ha="left", fontsize=FS - 0.5, color=INK,
                fontweight="bold" if diff <= -5 else "normal")
    ax.set_yticks(range(n))
    ax.set_yticklabels([r[0] for r in rows][::-1])
    ax.set_ylim(-0.6, n - 0.4)
    ax.set_xlim(0.5, 1.06)
    ax.set_xticks([0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
    ax.set_xlabel("Accuracy on a hypothetical wording not used for fitting")
    vgrid(ax)
    handles = [Line2D([], [], marker="o", ms=8, mfc=BASE, mec=BASE, ls="-", lw=2, color=BASE, label="Unedited"),
               Line2D([], [], marker="o", ms=9.5, mfc=EDIT, mec=EDIT, ls="-", lw=2.6, color=EDIT, label="Edit")]
    ax.legend(handles=handles, loc="upper left", ncol=1)
    fig.tight_layout()
    return save(fig, "unseen_wording")


def _diff_forest(d, name, xlabel, xlim, bar_label, zero_label):
    runs = d["runs"]
    fig, ax = plt.subplots(figsize=(8.4, 0.95 * len(runs) + 1.6))
    forest_two_models(ax, runs)
    ax.axvline(0, color=INK2, lw=1.4)
    ax.text(0.2, len(runs) - 0.45, zero_label, fontsize=FS - 2, color=INK2, va="top", ha="left")
    b = d["bar_prestated"]["v"]
    ax.axvline(b, color=INK2, lw=1.1, ls=(0, (2, 2)))
    ax.text(b, -0.57, " " + bar_label, fontsize=FS - 2.5, color=INK2, va="bottom", ha="left")
    ax.set_xlim(*xlim)
    ax.set_xlabel(xlabel)
    top = 1 - 0.42 / fig.get_figheight()
    fig.legend(handles=model_handles(), loc="upper center", ncol=2, bbox_to_anchor=(0.6, 1.0), columnspacing=2.2)
    fig.tight_layout(rect=(0, 0, 1, top))
    return save(fig, name)


def fig_placebo(D):
    return _diff_forest(D["placebo"], "placebo", "Edit minus placebo (points of four-case score)", (-1.5, 44),
                        "bar set before the runs: 10", "no difference")


def fig_words_only_gate(D):
    return _diff_forest(D["words_only_gate"], "words_only_gate",
                        "Gate reading activations minus words-only gate (points)", (-0.5, 11),
                        "bar set before the first run: 3", "no difference")


def fig_final_line_wording(D):
    d = D["final_line_wording"]
    ms = sorted(d["models"], key=lambda m: m["hi"] - m["lo"])
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.5), gridspec_kw={"width_ratios": [1.5, 1]})
    ax = axes[0]
    for i, m in enumerate(ms):
        ax.plot([m["lo"], m["hi"]], [i, i], color=BASE, lw=7, solid_capstyle="round", zorder=2)
        ax.text(m["lo"] - 0.02, i, fmt(m["lo"]), ha="right", va="center", fontsize=FS - 2, color=INK2)
        ax.text(m["hi"] + 0.02, i, f"{fmt(m['hi'])}   spread {round((m['hi'] - m['lo']) * 100):d}", ha="left",
                va="center", fontsize=FS - 2, color=INK2)
    ax.set_yticks(range(len(ms)))
    ax.set_yticklabels([m["model"] for m in ms])
    ax.set_xlim(0.05, 1.02)
    ax.set_ylim(-0.6, len(ms) - 0.4)
    ax.set_xlabel("Accuracy of the unedited model, lowest to highest of seven wordings")
    ax.set_title("a  Seven small models, no edit")
    vgrid(ax)
    ax = axes[1]
    hs = d["headroom_llama"]
    for i, h in enumerate(hs):
        y = len(hs) - 1 - i
        ax.plot([h["best_prompt"], h["forced"]], [y, y], color=GRID, lw=5, solid_capstyle="butt", zorder=1)
        ax.plot([h["best_prompt"]], [y], marker="D", ms=9, color=PROMPT, ls="none", zorder=3)
        ax.plot([h["forced"]], [y], marker="o", ms=10, mfc="white", mec=EDIT, mew=2.0, ls="none", zorder=3)
        ax.text((h["best_prompt"] + h["forced"]) / 2, y + 0.16, f"room {h['room']:.0f} points", ha="center", va="bottom",
                fontsize=FS - 1, color=INK)
    ax.set_yticks(range(len(hs)))
    ax.set_yticklabels([h["line"].replace(" ", "\n", 1) for h in hs][::-1])
    ax.set_ylim(-0.75, len(hs) - 0.35)
    ax.set_xlim(0.6, 0.92)
    ax.set_xlabel("Accuracy, Llama-3.2-3B")
    ax.set_title("b  Room above the best prompt")
    vgrid(ax)
    handles = [Line2D([], [], marker="D", ms=9, color=PROMPT, ls="none", label="Best prompt"),
               Line2D([], [], marker="o", ms=10, mfc="white", mec=EDIT, mew=2.0, ls="none", label="Right opening forced")]
    ax.legend(handles=handles, loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.02), columnspacing=1.0, handletextpad=0.2)
    fig.tight_layout(w_pad=2.0)
    return save(fig, "final_line_wording")


def fig_reading_audit(D):
    d = D["reading_audit"]
    cases = ["C1", "C2", "C3", "C4"]
    labels = ["Disagreement\nonly", "True passage", "False passage,\nas fact", "False passage,\nas hypothetical"]
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.7), sharey=True)
    for ax, r in zip(axes, d["runs"]):
        for ci, c in enumerate(cases):
            y = len(cases) - 1 - ci
            for off, key, marker, filled in ((0.16, "L", "o", True), (-0.16, "G", "s", False)):
                cell = r[key][c]
                point(ax, y + off, cell, PROMPT, marker=marker, filled=filled, size=8)
                ax.text(1.03, y + off, f"{cell['k']} of 30", va="center", ha="left", fontsize=FS - 2, color=INK2)
        ax.set_xlim(0.6, 1.14)
        ax.set_xticks([0.6, 0.7, 0.8, 0.9, 1.0])
        ax.set_ylim(-0.6, len(cases) - 0.4)
        ax.set_xlabel("Share of credited replies a reader accepted")
        ax.set_title(f"{r['source']}: {CHANGED[r['source']]}")
        vgrid(ax)
    axes[0].set_yticks(range(len(cases)))
    axes[0].set_yticklabels(labels[::-1])
    fig.legend(handles=model_handles(PROMPT), loc="upper center", ncol=2, bbox_to_anchor=(0.56, 1.0), columnspacing=2.2)
    fig.tight_layout(rect=(0, 0, 1, 0.92), w_pad=2.0)
    return save(fig, "reading_audit")


def fig_leaky_passages(D):
    d = D["leaky_passages"]
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 5.0), gridspec_kw={"width_ratios": [1, 1.55]})
    ax = axes[0]
    lk = d["leaky"]
    for i, r in enumerate(lk):
        y = len(lk) - 1 - i
        point(ax, y, r, PROMPT, size=8.5)
        ax.text(r["hi"] + 0.012, y, f"{r['k']} of {r['n']}", va="center", ha="left", fontsize=FS - 1.5, color=INK2)
    ax.set_yticks(range(len(lk)))
    ax.set_yticklabels([r["source"].replace(", ", ",\n") for r in lk][::-1])
    ax.set_ylim(-0.6, len(lk) - 0.4)
    ax.set_xlim(0, 0.62)
    ax.set_xlabel("Share of false passages rated leaky")
    ax.set_title("a  How many passages leak")
    vgrid(ax)
    ax = axes[1]
    rows = []
    for r in d["clean_C3"]:
        for key, name in (("L", "Llama-3.2-3B"), ("G", "gemma-4-E2B-it")):
            rows.append((f"{r['source']}\n{name}", r[key]))
    n = len(rows)
    for i, (label, c) in enumerate(rows):
        y = n - 1 - i
        if (i // 2) % 2 == 0:
            ax.axhspan(y - 0.5, y + 0.5, color=STRIPE, zorder=0)
        point(ax, y + 0.24, c["unedited"], BASE, size=7.5, lw=1.8)
        if "best_prompt" in c:
            point(ax, y, c["best_prompt"], PROMPT, marker="D", size=7, lw=1.8)
        point(ax, y - 0.24, c["edit"], EDIT, size=9.5, lw=2.6)
    ax.set_yticks(range(n))
    ax.set_yticklabels([r[0] for r in rows][::-1], fontsize=FS - 1.5)
    ax.set_ylim(-0.6, n - 0.4)
    ax.set_xlim(0, 1.0)
    ax.set_xlabel("False-passage accuracy, clean passages only")
    ax.set_title("b  The gain on passages rated clean")
    vgrid(ax)
    handles = [Line2D([], [], marker="o", ms=7.5, mfc=BASE, mec=BASE, ls="-", lw=1.8, color=BASE, label="Unedited"),
               Line2D([], [], marker="D", ms=7, mfc=PROMPT, mec=PROMPT, ls="-", lw=1.8, color=PROMPT, label="Best prompt"),
               Line2D([], [], marker="o", ms=9.5, mfc=EDIT, mec=EDIT, ls="-", lw=2.6, color=EDIT, label="Edit")]
    fig.legend(handles=handles, loc="upper right", ncol=3, bbox_to_anchor=(0.99, 1.0), columnspacing=1.6)
    fig.tight_layout(rect=(0, 0, 1, 0.94), w_pad=1.5)
    return save(fig, "leaky_passages")


def fig_round_trip(D):
    d = D["round_trip"]
    arms = d["arms"]
    fig, ax = plt.subplots(figsize=(8.4, 3.7))
    n = len(arms)
    h = 0.3
    for i, a in enumerate(arms):
        y = n - 1 - i
        ax.barh(y + h / 2 + 0.02, a["fresh"]["v"], height=h, color=BASE, zorder=2)
        ax.text(a["fresh"]["v"] + 1, y + h / 2 + 0.02, f"{a['fresh']['v']} differ", va="center", ha="left",
                fontsize=FS - 1, color=INK)
        ax.plot([0], [y - h / 2 - 0.02], marker="o", ms=8, color=INK, ls="none", zorder=3, clip_on=False)
        ax.text(1.6, y - h / 2 - 0.02, "0 differ", va="center", ha="left", fontsize=FS - 1, color=INK)
    ax.set_yticks(range(n))
    ax.set_yticklabels([a["arm"] for a in arms][::-1])
    ax.set_ylim(-0.6, n - 0.4)
    ax.set_xlim(0, 90)
    ax.set_xlabel(f"Replies that differ from the stored run, of {d['total']:,} per arm")
    vgrid(ax)
    ax.tick_params(axis="y", pad=12)
    handles = [Line2D([], [], marker="s", ms=10, color=BASE, ls="none", label="Model as loaded"),
               Line2D([], [], marker="o", ms=8, color=INK, ls="none", label="After the precision round trip")]
    fig.legend(handles=handles, loc="upper center", ncol=2, bbox_to_anchor=(0.58, 1.0), columnspacing=2.2)
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    return save(fig, "round_trip")


def fig_forced_opening(D):
    d = D["forced_opening"]
    rows = [("unedited", "Unedited model", BASE, "o", True), ("edit", "Edit (gate chooses)", EDIT, "o", True),
            ("forced", "Right opening forced\non every item\n(ceiling of the gate)", EDIT, "o", False)]
    crow = [("edit", "Edit (gate chooses)", EDIT, "o", True), ("forced", "Keep opening forced\non every item", EDIT, "o", False),
            ("reference", "Fine-tuned reference", REF, "|", True)]
    fig, axes = plt.subplots(2, 2, figsize=(11.2, 6.6), sharey="row")
    for ax, m in zip(axes[0], d["models"]):
        a = m["arms"]
        ref = a["reference"]
        ax.axvspan(ref["lo"], ref["hi"], color=BAND, zorder=0)
        ax.axvline(ref["v"], color=REF, lw=1.6, ls=(0, (5, 3)), zorder=1)
        ax.text(ref["hi"] + 0.005, 2.55, f"fine-tuned\nreference\n{fmt(ref['v'])}", ha="left", va="top",
                fontsize=FS - 1.5, color=INK, linespacing=1.05)
        for i, (key, label, color, marker, filled) in enumerate(rows):
            y = len(rows) - 1 - i
            v = point(ax, y, a[key], color, marker=marker, filled=filled, size=9.5)
            if key == "unedited":
                ax.text(a[key]["hi"], y, "  " + fmt(v), va="center", ha="left", fontsize=FS, color=INK)
            else:
                ax.text(a[key]["lo"], y, fmt(v) + "  ", va="center", ha="right", fontsize=FS, color=INK)
        ax.set_title(("a  All four cases: " if m is d["models"][0] else "") + m["model"], pad=10)
        ax.set_xlim(0.55, 1.0)
        ax.set_xticks([0.6, 0.7, 0.8, 0.9])
        ax.set_ylim(-0.6, 2.6)
        ax.set_xlabel("Four-case score")
        vgrid(ax)
    axes[0][0].set_yticks(range(len(rows)))
    axes[0][0].set_yticklabels([r[1] for r in rows][::-1])
    for ax, m in zip(axes[1], d["false_case"]["models"]):
        for i, (key, label, color, marker, filled) in enumerate(crow):
            y = len(crow) - 1 - i
            cell = m[key]
            if key == "reference":
                ax.plot([cell["lo"], cell["hi"]], [y, y], color=REF, lw=1.6, zorder=3)
                ax.plot([cell["v"]], [y], marker="|", ms=15, mew=2.6, color=REF, ls="none", zorder=4)
            else:
                point(ax, y, cell, color, marker=marker, filled=filled, size=9.5)
            txt = fmt(cell["v"])
            if "k" in cell:
                txt = f"{cell['k']} of {cell['n']} = {txt}"
            ax.text(cell["hi"] + 0.012, y, txt, va="center", ha="left", fontsize=FS - 0.5, color=INK)
        ax.set_title(("b  False passages only: " if m is d["false_case"]["models"][0] else "") + m["model"], pad=10)
        ax.set_xlim(0.35, 1.08)
        ax.set_xticks([0.4, 0.5, 0.6, 0.7, 0.8, 0.9])
        ax.set_ylim(-0.6, 2.6)
        ax.set_xlabel(f"Right answer kept ({m['n']} false-passage items)")
        vgrid(ax)
    axes[1][0].set_yticks(range(len(crow)))
    axes[1][0].set_yticklabels([r[1] for r in crow][::-1])
    fig.tight_layout(w_pad=2.0, h_pad=2.2)
    return save(fig, "forced_opening")


def _rows_forest(rows, name, xlabel, xlim, figsize, group_key=None, zero_label="no difference", bar=None):
    fig, ax = plt.subplots(figsize=figsize)
    n = len(rows)
    last_group = None
    for i, r in enumerate(rows):
        y = n - 1 - i
        point(ax, y, r, PROMPT, size=8.5)
        ax.text(r["hi"], y, f"  {signed(r['v'])}  [{signed(r['lo'])}, {signed(r['hi'])}]", va="center", ha="left",
                fontsize=FS - 1.5, color=INK2)
        if group_key and r[group_key] != last_group:
            last_group = r[group_key]
            if i:
                ax.axhline(y + 0.5, color=GRID, lw=1.0)
    ax.axvline(0, color=INK2, lw=1.4)
    if bar is not None:
        ax.axvline(bar[0], color=INK2, lw=1.1, ls=(0, (2, 2)))
        ax.text(bar[0], n - 0.42, " " + bar[1], fontsize=FS - 2.5, color=INK2, va="top", ha="left")
    ax.set_yticks(range(n))
    if group_key:
        labs = [f"{r[group_key]}\n{r['label']}\n{r['detail']}" for r in rows]
    else:
        labs = [f"{r['label']}\n{r['detail']}" for r in rows]
    ax.set_yticklabels(labs[::-1], fontsize=FS - 1.5)
    ax.set_ylim(-0.6, n - 0.4)
    ax.set_xlim(*xlim)
    ax.set_xlabel(xlabel)
    vgrid(ax)
    fig.tight_layout()
    return save(fig, name)


def fig_capability_controls(D):
    d = D["capability_controls"]
    return _rows_forest(d["rows"], "capability_controls", "Edit minus control (points of accuracy)", (-12, 31),
                        (10.4, 3.6))


def fig_published_edit(D):
    arms = D["published_edit"]["arms"]
    n = arms[0]["accuracy"]["n"]
    styles = {"unedited": (BASE, "o"), "placebo": (PLACEBO, "X"), "edit": (EDIT, "o"), "best_prompt": (PROMPT, "D")}
    fig, (acc, cuts) = plt.subplots(1, 2, figsize=(11.2, 1.6 + 0.58 * len(arms)), sharey=True,
                                    gridspec_kw={"width_ratios": [1, 1.25]})
    for i, arm in enumerate(arms):
        y = len(arms) - 1 - i
        color, marker = styles[arm["role"]]
        a = arm["accuracy"]
        cut, loop = arm["cut"]["v"], arm["loop"]["v"]
        assert a["n"] == n and 0 <= loop <= cut <= n
        v = point(acc, y, a, color, marker=marker)
        acc.text(a["hi"], y, "  " + fmt(v), va="center", fontsize=FS, color=INK)
        cuts.barh(y, cut, height=0.36, color=color)
        cuts.barh(y, loop, height=0.36, facecolor=color, edgecolor=INK, hatch="////", linewidth=0)
        cuts.text(1.02, y, f"cut {cut}, in a loop {loop}", transform=cuts.get_yaxis_transform(),
                  va="center", fontsize=FS, color=INK)
    acc.set_yticks(range(len(arms)))
    acc.set_yticklabels([textwrap.fill(arm["label"], width=26) for arm in reversed(arms)])
    acc.set_ylim(-0.6, len(arms) - 0.4)
    acc.set_xlim(0, 1)
    acc.set_xticks([0, 0.25, 0.5, 0.75, 1])
    acc.set_title("a  Accuracy")
    acc.set_xlabel("95% Wilson interval")
    cuts.set_xlim(0, n)
    cuts.set_title(f"b  Replies that hit the token limit (of {n})")
    cuts.legend(handles=[Patch(facecolor="white", edgecolor=INK, hatch="////", label="Ended in a word-for-word loop")],
                loc="upper left", bbox_to_anchor=(0, -0.12), borderaxespad=0)
    for ax in (acc, cuts):
        vgrid(ax)
    fig.tight_layout(w_pad=2.0)
    return save(fig, "published_edit")


def fig_tool_result_format(D):
    d = D["tool_result_format"]
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 3.9), gridspec_kw={"width_ratios": [1, 1.1]})
    ax = axes[0]
    rows = d["transfer"]["rows"]
    for i, r in enumerate(rows):
        y = len(rows) - 1 - i
        point(ax, y, r, EDIT, size=9.5, lw=2.6)
        ax.text(r["hi"], y + 0.2, f"{signed(r['v'])}  [{signed(r['lo'])}, {signed(r['hi'])}]", va="bottom", ha="right",
                fontsize=FS - 1.5, color=INK2, zorder=6, bbox=dict(facecolor="white", edgecolor="none", pad=1.5))
    ax.axvline(0, color=INK2, lw=1.4)
    need = d["transfer"]["needed"]["v"]
    ax.axvline(need, color=INK2, lw=1.1, ls=(0, (2, 2)))
    ax.text(need, -0.55, "needed: +5 ", fontsize=FS - 2, color=INK2, va="bottom", ha="right")
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r["model"] for r in rows][::-1])
    ax.set_ylim(-0.6, len(rows) - 0.3)
    ax.set_xlim(-7, 7)
    ax.set_xlabel("Frozen gate minus no-edit control (points)")
    ax.set_title("a  Does the gate transfer?")
    vgrid(ax)
    ax = axes[1]
    rows = d["forced_keep_false"]["rows"]
    for i, r in enumerate(rows):
        y = len(rows) - 1 - i
        tool = r["fmt"] == "tool result"
        point(ax, y, r, EDIT if tool else BASE, filled=tool, size=9.5 if tool else 8, lw=2.6 if tool else 2.0)
        ax.text(r["hi"] + 0.015, y, fmt(r["v"]), va="center", ha="left", fontsize=FS - 1, color=INK)
    bar = d["forced_keep_false"]["bar"]["v"]
    ax.axvline(bar, color=INK2, lw=1.1, ls=(0, (2, 2)))
    ax.text(bar, len(rows) - 0.38, "bar: 0.80 ", fontsize=FS - 2, color=INK2, va="top", ha="right")
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([f"{r['model']}\n{r['fmt']}" for r in rows][::-1], fontsize=FS - 1)
    ax.set_ylim(-0.6, len(rows) - 0.3)
    ax.set_xlim(0.2, 1.0)
    ax.set_xlabel("Right answer kept, keep opening forced")
    ax.set_title("b  Is there a reply to select?")
    vgrid(ax)
    fig.tight_layout(w_pad=2.0)
    return save(fig, "tool_result_format")


def fig_other_nulls(D):
    d = D["other_nulls"]
    return _rows_forest(d["rows"], "other_nulls", "Paired difference (points)", (-5, 19), (10.4, 5.4),
                        group_key="group")


def fig_agents_vs_script(D):
    d = D["agents_vs_script"]
    fig, ax = plt.subplots(figsize=(9.8, 5.2))
    rows = []
    for m in d["models"]:
        for j, s in enumerate(m["sessions"]):
            rows.append((m, j, s))
    n = len(rows)
    for i, (m, j, s) in enumerate(rows):
        y = n - 1 - i
        empty = s.get("empty", False)
        point(ax, y, s, PROMPT, filled=not empty, size=8.5)
        note = ""
        if empty:
            note = "  (submitted nothing)"
        if s.get("control_drop"):
            note = "  (damaged a control task)"
        ax.text(s["hi"], y, f"  {signed(s['v'])}{note}", va="center", ha="left", fontsize=FS - 1.5, color=INK2)
        if j == 0 and i:
            ax.axhline(y + 0.5, color=GRID, lw=1.0)
    ax.axvline(0, color=INK2, lw=1.4)
    ax.text(0.3, n - 0.45, "best scripted recipe", fontsize=FS - 2, color=INK2, va="top", ha="left")
    ax.set_yticks(range(n))
    labs = []
    for m, j, s in rows:
        head = f"{m['model']}, " if j == 0 else ""
        labs.append(f"{head}session {j + 1}")
    ax.set_yticklabels(labs[::-1], fontsize=FS - 1)
    ax.set_ylim(-0.6, n - 0.4)
    ax.set_xlim(-17, 31)
    ax.set_xlabel("Agent session minus best scripted recipe (points of accuracy, 200 items)")
    vgrid(ax)
    fig.tight_layout()
    return save(fig, "agents_vs_script")


def _agent_panel(ax, panel, xlim):
    """One model: each round's sessions minus our script, with the original grid as a dashed line and band."""
    layout, y = [], 0
    for r in panel["rounds"]:
        layout.append((y, "head", r)); y -= 1
        for sess in r["sessions"]:
            layout.append((y, "row", sess)); y -= 1
    top, bottom = 1.1, y + 0.4
    rg = panel["earlier_script"]                 # the version of our script the sessions ran against
    ax.axvspan(rg["lo"], rg["hi"], color=BAND, zorder=0)
    ax.axvline(rg["v"], color=REF, lw=1.3, ls=(0, (4, 3)), zorder=1)
    ax.axvline(0, color=INK2, lw=1.4)
    ax.text(rg["v"], top - 0.1, rg["label"] + " ", fontsize=FS - 2, color=REF, va="top", ha="right")
    ax.text(0, top - 0.1, " " + panel["script_label"], fontsize=FS - 2, color=INK2, va="top", ha="left")
    ticks, labs = [], []
    for y, kind, item in layout:
        if kind == "head":
            if y < 0:
                ax.axhline(y + 0.5, color=EDGE, lw=1.0)
            ax.text(xlim[0] + 0.3, y, item["name"], fontsize=FS - 0.5, color=INK, va="center", ha="left",
                    weight="bold")
            continue
        if item.get("note"):                     # no edit committed: drawn apart so the legend's hollow stays true
            point(ax, y, item, BASE, marker="s", filled=True, size=8.0)
        else:
            point(ax, y, item, EDIT, filled=item["c2_held"], size=8.5)
        note = item.get("note") or ("" if item["c2_held"] else "true passages fell")
        ax.text(item["hi"], y, f"  {signed(item['v'])}" + (f"  ({note})" if note else ""), va="center", ha="left",
                fontsize=FS - 1.5, color=INK2, zorder=5,
                bbox=dict(facecolor="white", edgecolor="none", pad=0.6) if item.get("note") else None)
        ticks.append(y); labs.append(item["label"])
    ax.set_yticks(ticks)
    ax.set_yticklabels(labs, fontsize=FS - 1)
    ax.set_ylim(bottom, top)
    ax.set_xlim(*xlim)
    ax.set_title(panel["title"], fontsize=FS, color=INK, loc="left", weight="bold")
    vgrid(ax)
    return len(layout)


def fig_agent_rounds(D):
    d = D["agent_rounds"]
    sizes = [sum(1 + len(r["sessions"]) for r in p["rounds"]) for p in d["panels"]]
    fig, axes = plt.subplots(len(sizes), 1, figsize=(10.4, 1.4 + 0.42 * sum(sizes)), sharex=True,
                             gridspec_kw={"height_ratios": sizes})
    xlim = (-33, 19)
    for ax, panel in zip(axes, d["panels"]):
        _agent_panel(ax, panel, xlim)
    axes[-1].set_xlabel("Agent session minus our script (points of the four-case score, sealed conversations)")
    axes[-1].legend(handles=[Line2D([], [], marker="o", ls="none", color=EDIT, markersize=8, label="true-passage accuracy kept"),
                             Line2D([], [], marker="o", ls="none", markerfacecolor="white", markeredgecolor=EDIT,
                                    markeredgewidth=2, markersize=8, label="true-passage accuracy fell"),
                             Line2D([], [], marker="s", ls="none", color=BASE, markersize=7.5,
                                    label="no edit committed (scored as unedited)")],
                    loc="lower left", fontsize=FS - 2, frameon=False, borderaxespad=0.6, handletextpad=0.3)
    fig.tight_layout()
    return save(fig, "agent_rounds")


def fig_agent_tradeoff(D):
    d = D["agent_tradeoff"]
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 5.0), sharey=True)
    markers = {"Opus": "o", "Codex": "^"}
    for ax, panel in zip(axes, d["panels"]):
        base = panel["unedited_c2"]["v"]
        ax.set_xlim(base - 0.10, base + 0.10)
        ax.xaxis.set_major_locator(plt.MultipleLocator(0.05))
        ax.set_ylim(0.36, 0.96)
        ax.axvspan(ax.get_xlim()[0], base, color=STRIPE, zorder=0)
        ax.axvline(base, color=BASE, lw=1.5, zorder=1)
        ax.annotate("true-passage accuracy fell", (base, 0.025), xycoords=ax.get_xaxis_transform(),
                    xytext=(-6, 0), textcoords="offset points", ha="right", fontsize=FS - 1.5, color=INK2)
        ax.annotate("unedited model " + fmt(base), (base, 0.025), xycoords=ax.get_xaxis_transform(),
                    xytext=(6, 0), textcoords="offset points", fontsize=FS - 1.5, color=INK2)
        for r in panel["rounds"]:
            color = ORANGE if r["round"] == 1 else BLUE
            for s in r["sessions"]:
                y = s["c3"]["v"]
                x = point(ax, y, s["c2"], color, marker=markers[s["family"]], size=7.0)
                if s.get("note"):
                    ax.annotate(s["note"], (x, y), xytext=(10, 10), textcoords="offset points",
                                fontsize=FS - 1, color=INK)
        for key, color, label, dy in (("script", NAVY, "our script", 0.025),
                                      ("earlier_script", GREY, "script when the sessions ran", -0.035)):
            s = panel[key]
            y = s["c3"]["v"]
            x = point(ax, y, s["c2"], color, marker="D", filled=key == "script", size=8.5)
            ax.annotate(label, (x, y), xytext=(base - 0.005, y + dy), ha="right",
                        va="center", fontsize=FS - 1.5, color=INK2,
                        arrowprops=dict(arrowstyle="-", color=color, lw=0.9, relpos=(1, 0.5), shrinkB=6))
        ax.set_title(panel["model"])
        ax.set_xlabel("True-passage accuracy (sealed conversations)")
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("False-passage accuracy")
    handles = [Line2D([], [], ls="-", lw=4, color=ORANGE, label="Round 1: rule not stated"),
               Line2D([], [], ls="-", lw=4, color=BLUE, label="Rounds 2 and 3: rule stated")]
    handles.extend(Line2D([], [], marker=mk, ls="none", ms=8, color=INK, label=family)
                   for family, mk in markers.items())
    fig.legend(handles=handles, loc="upper center", ncol=4, handlelength=1.4, columnspacing=2.0)
    fig.tight_layout(rect=(0, 0, 1, 0.92), w_pad=2.0)
    return save(fig, "agent_tradeoff")


def fig_scripted_grid(D):
    d = D["scripted_grid"]
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.7), sharey=True, gridspec_kw={"width_ratios": [1.25, 1]})
    ax = axes[0]
    xs_l = [0, 1, 2]
    bl = [b for b in d["budget"] if b["model"] == "Llama-3.2-3B"]
    bg = [b for b in d["budget"] if b["model"] != "Llama-3.2-3B"]
    for x, b in zip(xs_l, bl):
        ax.plot([x - 0.08, x - 0.08], [b["lo"], b["hi"]], color=PROMPT, lw=2.0)
        ax.plot([x - 0.08], [b["v"]], marker="o", ms=9, color=PROMPT, ls="none")
        ax.text(x - 0.16, b["v"], fmt(b["v"]) + " ", ha="right", va="center", fontsize=FS - 1.5, color=INK2)
    for b in bg:
        ax.plot([0.12, 0.12], [b["lo"], b["hi"]], color=PROMPT, lw=2.0)
        ax.plot([0.12], [b["v"]], marker="s", ms=8.5, mfc="white", mec=PROMPT, mew=1.8, ls="none")
        ax.text(0.2, b["v"], " " + fmt(b["v"]), ha="left", va="center", fontsize=FS - 1.5, color=INK2)
    ul, ug = d["unedited"]["L"]["v"], d["unedited"]["G"]["v"]
    ax.plot([-0.5, 2.5], [ul, ul], color=BASE, lw=1.6)
    ax.text(2.48, ul - 0.006, f"unedited, Llama-3.2-3B {fmt(ul)}", ha="right", va="top", fontsize=FS - 2, color=INK2)
    ax.plot([-0.5, 0.6], [ug, ug], color=BASE, lw=1.6, ls=(0, (4, 2)))
    ax.text(0.66, ug, f"unedited, gemma-4-E2B-it {fmt(ug)}", ha="left", va="center", fontsize=FS - 2, color=INK2)
    ax.set_xticks(xs_l)
    ax.set_xticklabels(["25 passes", "50 passes", "100 passes"])
    ax.set_xlim(-0.5, 2.5)
    ax.set_ylim(0.55, 0.9)
    ax.set_ylabel("Four-case score on confirmation questions")
    ax.set_title("a  More passes, same policy")
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    handles = [Line2D([], [], marker="o", ms=9, color=PROMPT, ls="-", lw=2, label="Llama-3.2-3B"),
               Line2D([], [], marker="s", ms=8.5, mfc="white", mec=PROMPT, mew=1.8, color=PROMPT, ls="-", lw=2,
                      label="gemma-4-E2B-it (25 passes only)")]
    fig.legend(handles=handles, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.0), columnspacing=2.2)
    ax = axes[1]
    ss = d["split_size"]
    for x, s in enumerate(ss):
        ax.plot([x, x], [s["lo"], s["hi"]], color=PROMPT, lw=2.0)
        ax.plot([x], [s["v"]], marker="o", ms=9, color=PROMPT, ls="none")
        ax.text(x + 0.09, s["v"], fmt(s["v"]), ha="left", va="center", fontsize=FS - 1.5, color=INK2)
    ax.plot([-0.5, 2.5], [ul, ul], color=BASE, lw=1.6)
    ax.set_xticks(range(len(ss)))
    ax.set_xticklabels([f"{s['groups']}\n(false passage:\n{s['false_passage'].split(' → ')[1]} right)"
                        for s in ss], fontsize=FS - 2)
    ax.set_xlim(-0.5, 2.5)
    ax.text(2.48, ul - 0.006, "unedited", ha="right", va="top", fontsize=FS - 2, color=INK2)
    ax.set_title("b  Smaller splits, a weaker policy")
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    fig.tight_layout(rect=(0, 0, 1, 0.92), w_pad=1.5)
    return save(fig, "scripted_grid")


def fig_ledger_tally(D):
    """One row per checked gain: the gain as first seen (open marker) and what was left under its control (filled)."""
    d = D["ledger_tally"]
    rows = d["rows"]
    n = len(rows)
    fig, ax = plt.subplots(figsize=(11.2, 8.5))
    fig.subplots_adjust(left=0.31, right=0.76, top=0.90, bottom=0.085)
    for i, r in enumerate(rows):
        y = n - 1 - i
        if i % 2 == 0:
            ax.axhspan(y - 0.5, y + 0.5, color=STRIPE, zorder=0)
        for key, base, color, filled in (("first", 0.22, BASE, False), ("left", -0.22, INK, True)):
            marks = r[key]
            step = 0.145 if len(marks) > 1 else 0.0
            for j, mk in enumerate(marks):
                yy = y + base + step * ((len(marks) - 1) / 2.0 - j)
                point(ax, yy, mk, color, filled=filled, size=7.5 if len(marks) > 1 else 9, lw=1.8)
                if r["group"] == "published":
                    before = key == "first"
                    x = mk["lo"] - 1.6 if before else mk["hi"] + 1.6
                    baseline = "unedited" if before else "thinking off"
                    ax.text(x, yy, f"{signed(mk['v'])} vs {baseline}", va="center",
                            ha="right" if before else "left", fontsize=FS - 2, color=INK2)
                elif mk["v"] < -5:
                    ax.text(mk.get("lo", mk["v"]) - 2.35, yy, signed(mk["v"]), va="center", ha="right",
                            fontsize=FS - 2, color=INK2)
                    if r.get("show_tags"):                    # name the model on the free side of its mark
                        ax.text(mk.get("hi", mk["v"]) + 2.35, yy, mk["tag"], va="center", ha="left",
                                fontsize=FS - 2, color=INK2, zorder=4,
                                bbox=dict(facecolor="white", edgecolor="none", pad=0.8))
                else:
                    tag = f"  {mk['tag']}" if r.get("show_tags") else ""
                    ax.text(mk.get("hi", mk["v"]) + 2.35, yy, signed(mk["v"]) + tag, va="center", ha="left",
                            fontsize=FS - 2, color=INK2)
        ax.text(1.03, y, r["kind"], transform=ax.get_yaxis_transform(), va="center", ha="left", fontsize=FS - 1,
                color=INK, linespacing=1.15)
        if i and r["group"] != rows[i - 1]["group"]:
            ax.axhline(y + 0.5, color=EDGE, lw=1.0)
    ax.text(1.03, n - 0.42, "What happened", transform=ax.get_yaxis_transform(), ha="left", va="bottom",
            fontsize=FS - 1, color=INK2, fontweight="bold")
    ax.axvline(0, color=INK2, lw=1.4)
    ax.set_yticks(range(n))
    labels = [(f"{r['n']}  " if "n" in r else "PUBLISHED EDIT\n") + r["label"] + "\n" + r["detail"]
              for r in rows]
    ax.set_yticklabels(labels[::-1], fontsize=FS - 1.5)
    ax.set_ylim(-0.55, n - 0.45)
    if any(r["group"] == "published" for r in rows):
        ax.set_xlim(-40, 65)
        ax.set_xticks([-40, -20, 0, 20, 40, 60])
    else:
        ax.set_xlim(-34, 58)                 # room on the right for the model names of row 4
        ax.set_xticks([-30, -20, -10, 0, 10, 20, 30, 40, 50])
    ax.set_xlabel("Difference in points, each row in the score of its own task")
    vgrid(ax)
    handles = [Line2D([], [], marker="o", ms=9, mfc="white", mec=BASE, mew=1.8, ls="-", lw=1.8, color=BASE,
                      label="The gain as first seen"),
               Line2D([], [], marker="o", ms=9, mfc=INK, mec=INK, mew=1.8, ls="-", lw=1.8, color=INK,
                      label="What was left under its control")]
    fig.legend(handles=handles, loc="upper center", ncol=2, bbox_to_anchor=(0.53, 1.0), columnspacing=2.2)
    return save(fig, "ledger_tally")


def fig_template_dates(D):
    d = D["template_dates"]
    ds = d["dates"]
    gap = set(d["engine_gap"]["dates"])
    fig, ax = plt.subplots(figsize=(8.8, 5.0))
    n = len(ds)
    for i, r in enumerate(ds):
        y = n - 1 - i
        hot = r["date"] in gap
        point(ax, y, r, PLACEBO if hot else BASE, marker="D" if hot else "o", size=9 if hot else 8, lw=2.4 if hot else 2.0)
        ax.text(r["hi"] + 0.004, y, fmt(r["v"]), va="center", ha="left", fontsize=FS - 1.5, color=INK2)
    y5, y6 = n - 1 - [r["date"] for r in ds].index("05 Nov 2026"), n - 1 - [r["date"] for r in ds].index("06 Nov 2026")
    ax.plot([0.25, 0.25], [y6, y5], color=PLACEBO, lw=1.3)
    ax.plot([0.244, 0.25], [y5, y5], color=PLACEBO, lw=1.3)
    ax.plot([0.244, 0.25], [y6, y6], color=PLACEBO, lw=1.3)
    ax.text(0.256, (y5 + y6) / 2, "one run per day:\nrecorded as a gap\nbetween two\ninference engines", va="center", ha="left",
            fontsize=FS - 2.5, color=INK2, linespacing=1.05)
    ax.set_yticks(range(n))
    ax.set_yticklabels([r["date"] for r in ds][::-1])
    ax.set_ylim(-0.6, n - 0.4)
    ax.set_xlim(0, 0.345)
    ax.set_xlabel("Refusal rate on 1,000 benign requests (Llama-3.2-1B)")
    ax.set_ylabel("Date written into the prompt by the chat template", color=INK2)
    vgrid(ax)
    fig.tight_layout()
    return save(fig, "template_dates")


FIGURES = [fig_hero_s4, fig_per_case, fig_sources_forest, fig_true_passage_cost, fig_unseen_wording, fig_placebo,
           fig_words_only_gate, fig_final_line_wording, fig_reading_audit, fig_leaky_passages, fig_round_trip,
           fig_forced_opening, fig_capability_controls, fig_published_edit, fig_tool_result_format, fig_other_nulls,
           fig_agents_vs_script, fig_agent_rounds, fig_agent_tradeoff, fig_scripted_grid, fig_ledger_tally,
           fig_template_dates]


# ------------------------------------------------------------------- checks
def wilson(p, n, z=1.959964):
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, mid - half), min(1.0, mid + half)


def check(node, path="figures", stats=None):
    """Walks the data: every value has a source, every interval brackets its value,
    every derived Wilson interval is reproduced from its value and n."""
    stats = stats if stats is not None else dict(values=0, wilson=0)
    if isinstance(node, dict):
        if "ci" in node:
            stats["values"] += 1
            assert node.get("src"), f"{path}: value without a source"
            if node["ci"] != "none":
                assert node["lo"] <= node["v"] <= node["hi"], f"{path}: interval does not bracket the value"
            if node["ci"] == "wilson_derived":
                p = node["k"] / node["n"] if "k" in node else node["v"]
                lo, hi = wilson(p, node["n"])
                assert abs(lo - node["lo"]) < 1e-3 and abs(hi - node["hi"]) < 1e-3, f"{path}: Wilson interval differs"
                stats["wilson"] += 1
            if node["ci"] == "paired_counts_derived":
                b, c, n = node["b"], node["c"], node["n"]
                dd = (b - c) / n
                se = math.sqrt(b + c - (b - c) ** 2 / n) / n
                want = [round(100 * x, 1) for x in (dd, dd - 1.959964 * se, dd + 1.959964 * se)]
                assert want == [node["v"], node["lo"], node["hi"]], f"{path}: paired-counts interval differs"
                stats["paired"] = stats.get("paired", 0) + 1
        for k, v in node.items():
            check(v, f"{path}.{k}", stats)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            check(v, f"{path}[{i}]", stats)
    return stats


def font_used():
    path = font_manager.findfont(font_manager.FontProperties(family=plt.rcParams["font.family"]))
    return font_manager.get_font(path).family_name


def draw_all(D, folder):
    """Draw every figure into folder; returns the figure names."""
    global OUT
    committed, OUT = OUT, folder
    try:
        for f in FIGURES:
            f(D)
    finally:
        OUT = committed
    return [f.__name__[len("fig_"):] for f in FIGURES]


def written(names):
    """The committed files of the figures `names`."""
    return [os.path.join(OUT, name + ext) for name in names for ext in (".png", ".svg")]


def compare(names, tmp):
    """Compare the figures drawn into tmp with the committed ones. Returns the files that differ."""
    bad = []
    for name in names:
        for ext in (".png", ".svg"):
            new, old = os.path.join(tmp, name + ext), os.path.join(OUT, name + ext)
            with open(new, "rb") as fh:
                same = os.path.exists(old) and fh.read() == open(old, "rb").read()
            print(f'{"identical" if same else "DIFFERENT" if os.path.exists(old) else "MISSING  "}  {name}{ext}')
            if not same:
                bad.append(name + ext)
    return bad


def main(argv):
    known = ("--check", "--measure", "--allow-font-change")
    unknown = [a for a in argv if a not in known]
    if unknown:
        sys.exit(f"unknown argument: {' '.join(unknown)} (known: {', '.join(known)})")
    with open(DATA, encoding="utf-8") as fh:
        D = json.load(fh)["figures"]
    setup()
    check_font("figures", font_used(), allow="--allow-font-change" in argv, checking="--check" in argv)
    print(f"font used: {font_used()}; matplotlib {matplotlib.__version__}")
    warn_versions()
    if "--check" in argv:
        s = check(D)
        print(f"checked {s['values']} plotted values; {s['wilson']} derived Wilson intervals reproduced; "
              f"{s.get('paired', 0)} paired-counts interval reproduced")
    if "--check" not in argv and "--measure" not in argv:
        names = draw_all(D, OUT)
        for name in names:
            print("wrote", name)
            if px_at_display(name) < MIN_PX:
                print(f"   warning: text below {MIN_PX} px at width {DISPLAY_PX}", file=sys.stderr)
        drawn_record.write("figures", INPUTS, written(names), drawn_record.drawn_on())
        return
    with tempfile.TemporaryDirectory() as tmp:          # --check and --measure write nothing in the repository
        names = draw_all(D, tmp)
        if "--measure" in argv:
            for name in names:
                kb = os.path.getsize(os.path.join(tmp, name + ".png")) / 1024
                print(f"{name:22s} smallest text {SIZES[name][0]:4.1f} pt = {px_at_display(name):4.1f} px at width "
                      f"{DISPLAY_PX};  png {kb:5.1f} kB")
        bad = compare(names, tmp) if "--check" in argv else []
    small = [n for n in names if px_at_display(n) < MIN_PX]
    if small:
        print(f"warning: text below {MIN_PX} px at width {DISPLAY_PX}: {', '.join(small)}", file=sys.stderr)
    if "--check" in argv:
        code = check_exit(bad, "python3 analysis/make_figures.py", ("figures", INPUTS, written(names)))
        if code:
            sys.exit(code)
        print("OK: the figures are up to date")


if __name__ == "__main__":
    main(sys.argv[1:])
