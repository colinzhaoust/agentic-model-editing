# Words, numbers and figures

A figure's first caption sentence states its point. Follow it with the population, comparison and uncertainty needed to read the evidence. Name the unedited model, placebo and best prompt directly. Give every image sentence-length alt text describing the panels, marks and conclusion; colour alone must never identify an arm.

## Palette and type

The five named colours come from `assets/palette.py`:

Colour | Value | Meaning
--- | --- | ---
NAVY | `#0d366b` | Ink: outlines and running text.
BLUE | `#2a78d6` | The edit and what it changes.
ORANGE | `#eb6834` | A look-alike: placebo, false passage or confound.
GREEN | `#2e9e6b` | The referee's verdict, a tick or the right reply.
GREY | `#8f8e89` | The unedited model, baselines and anything inactive or spent.

Sketches use matplotlib's xkcd font selection, falling back to an installed font; the script reports the actual choice. They use 13-point body text, 16-point panel questions and 18-point titles on a 1700-pixel-wide canvas at 125 dpi, displayed at 850 pixels. Do not download fonts. Data figures use DejaVu Sans at a base 12.5 points, SVG plus PNG at 200 dpi; their canvases range from 8.4 to 11.2 inches wide. Use a maximum display width of 850 pixels, shrinking to the available screen width. The map uses DejaVu Sans, with a minimum 22-pixel label on its 1700-pixel canvas. Text pages use the reader's Markdown font; code uses a monospace font.

## Keep diagrams and measurements distinct

Sketches explain relationships and never carry measured numbers. Data figures are generated from recorded inputs and are never hand-drawn. Use explicit labels and marker shapes as well as colour. The existing research figures use additional baseline greys and a warm placebo shade; preserve their recorded styles until their owners update them. The opening case has real input, before/after replies and three referee differences in [examples/opening_case](../examples/opening_case/README.md); use a clean data figure for those values.

## Regenerate figures

Run these commands from the repository root with the listed optional plotting dependencies already installed. They do not download inputs. The maintainer owns the figure directories.

Family | Inputs | Command | Outputs
--- | --- | --- | ---
All thirteen sketches, S01–S13 | Drawing functions and docstrings in `assets/make_sketches.py`; `assets/palette.py` | `python assets/make_sketches.py` | `assets/sketches/*.png` and `CAPTIONS.md`; requires matplotlib and numpy.
Research data figures | `analysis/figure_data.json` | `python analysis/make_figures.py --check` | All SVG/PNG pairs in `figures/`; requires matplotlib; also checks Wilson intervals.
Field map | `related_work/papers.yaml` and catalogue placement rules | `python related_work/render_map.py` | `assets/map/space_map.svg` and `.png`; see the renderer for optional PNG support.
Map page and methods links | Related-work catalogue and built-in registry | `python space/render_map_page.py` and `python space/render_methods.py` | `space/map.md` and `space/methods_in_code.md`.
Opening case evidence | Seeded toy experiment | `python examples/opening_case/generate.py` | `examples/opening_case/input.json` and `output.json`; drawing the opening figure is a separate maintainer step.

For sketches, `python assets/make_sketches.py --check` renders into a temporary directory and compares the committed images; `--measure` reports word counts, colours and layout. Use `python related_work/render_map.py --check` to check the map. Fonts can differ across installations, so an image comparison needs the same fonts and plotting versions.

## Float display

Human scores and intervals use 3 decimals. Vector entries use 4 significant digits, with `…` after the first four entries. A one-line policy summary uses `vector[12]` to show a vector's size. Displayed state digests hash a canonical form with floats rounded to 10 significant digits. The baseline fingerprint and checkpoint checksums stay exact: they verify restoration or saved data, not presentation. `--json`, JSON-lines server responses and machine result records keep full precision. Rounding makes the examples insensitive to ordinary last-bit library-math differences; it does not turn approximate values at a rounding boundary into exact measurements.

```python
# tested
from agentic_model_editing.display import human, number
print(number(0.8135461760461761))
print(human([0.9980525583, 0.0623782849, 0.0000123456, -2.345678, 9.0], vectors=True))
```

```text
0.814
[0.9981, 0.06238, 1.235e-05, -2.346, …]
```
