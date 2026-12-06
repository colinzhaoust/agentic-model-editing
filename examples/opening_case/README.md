# A repaired toy answer

The routed edit changes one sealed toy reply from the wrong answer to the gold answer. `input.json` contains that item's actual prompt, gold, group and run settings; `output.json` contains both replies and the referee's three comparisons across all 200 sealed items. The single item illustrates the edit; it does not establish the claim by itself.

Regenerate from the repository root with `python examples/opening_case/generate.py`, or verify with `python examples/opening_case/generate.py --check`. The script runs the same `toy.habit` / `grid.route` experiment as the front page, with seed 0 and a 25-pass budget. No model download is needed. Scores in the figure input are formatted strings; the experiment's full result retains numerical precision.

Use these files for a clean, data-derived figure. Keep schematic sketches free of measured numbers; see [the style guide](../../docs/style.md).
