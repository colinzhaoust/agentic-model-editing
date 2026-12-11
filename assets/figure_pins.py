"""The library versions and fonts that drew the committed images, and the checks both figure scripts run.

Read next: assets/REQUIREMENTS-figures.txt (the pins themselves).

Used by assets/make_sketches.py and analysis/make_figures.py:
- warn_versions() prints a warning, and does not stop, when an installed library differs from its pin;
- check_font() stops with one message when the font found differs from the one recorded, unless the caller
  passes allow=True (the scripts' --allow-font-change).
- small_png() turns a rendered PNG into a palette PNG (at most 128 colours, no dithering), which keeps every
  image under 300 kB with no visible change.
- check_exit() gives a `--check` its exit code: 0 up to date, 1 stale, 3 (NOT_COMPARABLE) when the files differ
  and a library is not the pinned version, so the difference says nothing about the content. A script that
  cannot import its plotting libraries exits 4 (NOT_DRAWN) through not_drawn(). related_work/render_map.py
  uses the same four codes, and scripts/check.py reports 3 and 4 as SKIP instead of failing.
  Stale is decided first by the record of the last draw (assets/drawn_record.py), which holds on any machine;
  bytes decide only where the images were drawn.
"""
import importlib
import re
import sys
from pathlib import Path

import drawn_record

PINS = Path(__file__).resolve().parent / 'REQUIREMENTS-figures.txt'
IMPORT_NAME = {'Pillow': 'PIL'}
PNG_COLOURS = 128
NOT_COMPARABLE, NOT_DRAWN = 3, 4


def not_drawn(exc):
    """The exit of a figure script whose plotting libraries cannot be imported: one line, exit code 4."""
    print(f'NOT DRAWN: {exc}. Install the libraries of assets/{PINS.name} to draw or check the images.',
          file=sys.stderr)
    return SystemExit(NOT_DRAWN)


def check_exit(bad, redraw, record=None):
    """Exit code of a `--check`; prints why. `bad` are the files whose bytes differ from a fresh draw, `redraw`
    is the command, `record` is (kind, inputs, outputs): what the script reads and writes now."""
    if record:
        stale = drawn_record.problems(*record)
        if stale:
            print(f'STALE: {"; ".join(stale)}; run {redraw}', file=sys.stderr)
            return 1
    if not bad:
        return 0
    libs, _ = pinned()
    other = {name: installed(name) for name, want in libs.items() if installed(name) != want}
    if other:
        print(f'NOT COMPARABLE: {len(bad)} files differ, but they were drawn with {libs} and this is {other}',
              file=sys.stderr)
        return NOT_COMPARABLE
    if record and not drawn_record.same_place(record[0], drawn_record.drawn_on()):
        print(f'OK by the record: the inputs and the committed files have the hashes of the last draw. '
              f'A draw here differs in bytes in {len(bad)} file(s), which is expected: this is '
              f'{drawn_record.drawn_on()}, and they were drawn on {drawn_record.read()[record[0]]["drawn_on"]}.')
        return 0
    print(f'STALE: {", ".join(bad)}; run {redraw}', file=sys.stderr)
    return 1


def pinned():
    """(libraries, fonts) as recorded: {'matplotlib': '3.5.1', ...}, {'sketches': 'Comic Sans MS', ...}."""
    libs, fonts = {}, {}
    for line in PINS.read_text(encoding='utf-8').splitlines():
        lib = re.match(r'^\s*([A-Za-z0-9_.-]+)==(\S+)\s*$', line)
        if lib:
            libs[lib.group(1)] = lib.group(2)
        font = re.match(r'^#\s*font\s+(\w+):\s*(.+?)\s*$', line)
        if font:
            fonts[font.group(1)] = font.group(2)
    return libs, fonts


def installed(name):
    return importlib.import_module(IMPORT_NAME.get(name, name)).__version__


def warn_versions():
    """Print one warning per library whose installed version is not the pinned one. Returns the differences."""
    libs, _ = pinned()
    diff = {name: (want, installed(name)) for name, want in libs.items() if installed(name) != want}
    for name, (want, have) in diff.items():
        print(f'warning: {name} {have} is installed, the committed images were drawn with {name}=={want} '
              f'({PINS.name}); a redraw may differ by a few pixels', file=sys.stderr)
    return diff


def check_font(kind, found, allow=False, checking=False):
    """Stop when the font found differs from the one recorded for `kind` ('sketches' or 'figures').

    With checking=True (a `--check`) another font means the files cannot be compared: exit code 3."""
    want = pinned()[1][kind]
    if found == want:
        return
    message = (f'the {kind} were drawn with the font "{want}", but this machine gives "{found}"')
    if checking and not allow:
        print(f'NOT COMPARABLE: {message}, so a redraw cannot match the committed files.', file=sys.stderr)
        raise SystemExit(NOT_COMPARABLE)
    if allow:
        print(f'warning: {message}; going on because of --allow-font-change. Record the new font in '
              f'assets/{PINS.name} in the same commit.', file=sys.stderr)
        return
    sys.exit(f'FONT CHANGED: {message}. Nothing was written. Install "{want}", or pass --allow-font-change '
             f'and record the new font in assets/{PINS.name}.')


def small_png(path):
    """Rewrite a PNG as a palette PNG of at most PNG_COLOURS colours, without dithering. Deterministic.

    Median cut alone can merge a colour that covers few pixels (a small orange pill) into a muddy average,
    so the five palette colours and white are kept exactly: median cut picks the other entries, and every
    pixel then takes the nearest entry of the combined palette."""
    import numpy as np
    from PIL import Image
    from palette import NAMES
    keep = [tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in NAMES] + [(255, 255, 255)]
    with Image.open(path) as image:
        rgb = image.convert('RGB')
    base = rgb.quantize(colors=PNG_COLOURS - len(keep), method=Image.MEDIANCUT, dither=Image.NONE)
    entries = base.getpalette()[:3 * len(base.getcolors())]
    colours = [tuple(entries[i:i + 3]) for i in range(0, len(entries), 3)]
    colours = keep + [c for c in colours if c not in keep]
    pixels = np.asarray(rgb).reshape(-1, 3)
    unique, where = np.unique(pixels, axis=0, return_inverse=True)
    table = np.array(colours, dtype=np.int32)
    nearest = ((unique[:, None, :].astype(np.int32) - table[None, :, :]) ** 2).sum(axis=2).argmin(axis=1)
    small = Image.fromarray(nearest.astype(np.uint8)[where].reshape(rgb.size[1], rgb.size[0]), 'P')
    small.putpalette([v for c in colours for v in c])
    small.save(path, optimize=True)
    return path
