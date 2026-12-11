"""A record of what drew the committed images, so that a stale image is found on any machine.

Read next: assets/figure_pins.py (the library pins and the exit codes of a `--check`).

    python3 assets/drawn_record.py --check    every recorded input and image still has its recorded hash
                                              (standard library only; exit 0 yes, 1 no)

Why it exists. The four drawing scripts (analysis/make_figures.py, assets/make_overview.py,
assets/make_sketches.py, related_work/render_map.py) check their images by drawing them again and comparing
bytes. That only works where the images were drawn: the same matplotlib built with another FreeType measures
text about a pixel differently, so every file differs although nothing changed. A check that fails for that
reason cannot say whether an image is stale.

What it records. When a script writes its images it also writes one entry in assets/drawn_record.json:
the SHA-256 of every input (the data, the script, the modules the picture depends on), the SHA-256 of every
image written, and where they were drawn (operating system, processor, FreeType build). Two checks follow.
- On any machine, with or without plotting libraries: the inputs and the images still have the recorded
  hashes (`problems`). A changed number, a changed script or a replaced image fails here.
- Where the images were drawn (`same_place`): the script also draws again and compares bytes. Elsewhere it
  draws again, which shows the script still runs, and reports the byte differences without failing.

The file is written by the scripts; never edit it by hand. A change to an input, a comment in a script
included, needs a redraw: where the images were drawn that gives the same bytes and only updates the record.
"""
import argparse
import hashlib
import json
import platform
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RECORD = Path('assets') / 'drawn_record.json'
KINDS = ('figures', 'map', 'overview', 'sketches')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def relative(path, root=REPO):
    return Path(path).resolve().relative_to(Path(root).resolve()).as_posix()


def read(root=REPO):
    path = Path(root) / RECORD
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}


def drawn_on():
    """Where a drawing is made, as one line: text is measured by FreeType, so its build is part of the place."""
    from matplotlib import ft2font
    return (f'{platform.system()} {platform.machine()}, '
            f'FreeType {ft2font.__freetype_version__} ({ft2font.__freetype_build_type__})')


def write(kind, inputs, outputs, place, root=REPO, partial=False):
    """Record a draw of `kind`. With partial=True (some of the images were drawn) only the hashes of the
    images in `outputs` are updated, so a changed input stays visible until everything is drawn again."""
    records = read(root)
    hashes = {relative(p, root): sha(p) for p in outputs}
    if partial and kind in records:
        records[kind]['outputs'].update(hashes)
    else:
        records[kind] = {'drawn_on': place, 'inputs': {relative(p, root): sha(p) for p in inputs},
                         'outputs': hashes}
    (Path(root) / RECORD).write_text(json.dumps(records, indent=1, sort_keys=True) + '\n', encoding='utf-8')


def problems(kind, inputs=None, outputs=None, root=REPO):
    """Why the images of `kind` cannot be taken as up to date; an empty list when they can.

    The recorded files are hashed again. With `inputs` and `outputs` (what the script reads and writes now)
    the two lists are compared with the record as well, so a new figure without an entry is found."""
    entry = read(root).get(kind)
    if entry is None:
        return [f'no record of a draw of the {kind} in {RECORD.as_posix()}']
    found = []
    for label, now, reason in (('inputs', inputs, 'changed since the images were drawn'),
                               ('outputs', outputs, 'is not the file the last draw wrote')):
        names = set(entry[label]) | ({relative(p, root) for p in now} if now is not None else set())
        for name in sorted(names):
            path = Path(root) / name
            if name not in entry[label]:
                found.append(f'{name} is not in the record')
            elif not path.exists():
                found.append(f'{name} is in the record but not in the repository')
            elif sha(path) != entry[label][name]:
                found.append(f'{name} {reason}')
    return found


def same_place(kind, place, root=REPO):
    """True when the images of `kind` were drawn where `place` (a drawn_on() line) says we are now."""
    return read(root).get(kind, {}).get('drawn_on') == place


def main(root=REPO):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--check', action='store_true', help='hash every recorded input and image again')
    parser.parse_args()
    bad = 0
    for kind in KINDS:
        found = problems(kind, root=root)
        entry = read(root).get(kind, {})
        print(f'{"STALE" if found else "ok   "}  {kind}: {len(entry.get("inputs", {}))} inputs, '
              f'{len(entry.get("outputs", {}))} files, drawn on {entry.get("drawn_on", "?")}')
        for line in found:
            print(f'       {line}')
        bad += bool(found)
    if bad:
        print('STALE: draw the images again with the script that makes them (docs/testing.md, '
              '"Checks that need the figure libraries")', file=sys.stderr)
    return int(bool(bad))


if __name__ == '__main__':
    raise SystemExit(main())
