# Add a tool

Save this as `my_tool.py`:

```python
# tested
from agentic_model_editing import tool, Param
@tool("example.head", version="1-A", kind="edit",
      placebo=lambda args, rng, info: dict(args, layer=(args["layer"]+rng.randrange(1, info["n_layers"])) % info["n_layers"]))
def head(subject, layer: int = Param(1, ge=0), head: int = Param(0, ge=0), factor: float = Param(0., ge=0, le=2)):
    """Scale a head at layer one; another head is its placebo."""
    return subject.scale_head(layer, head, factor)
from agentic_model_editing.checks import check_tool
check_tool(head).assert_ok()
```

Run `ame check my_tool.py`. Use it with `ame run config.json --plugin my_tool.py`, or install it as a [plugin package](plugins.md). `ame new tool my.tool` writes a commented version and a runnable unittest. `ame describe example.head` needs the plugin loaded, with `--plugin my_tool.py` or `AME_PLUGINS=my_tool.py`; its last line is an example call that runs when copied.

All parameters after `subject` need JSON-compatible type annotations. `Param` adds bounds, choices and documentation. Read tools declare the number of public model calls in `cost`. Edit tools usually cost zero. The checker supplies generic sample arguments for common names; for other required arguments add `example={"argument": value}` to the decorator. Native-only tools declare `backends=("hf",)`.

Three common mistakes:

- `head: parameter 'factor' needs a type annotation; write factor: float` means the signature is incomplete. Add the annotation.
- `example.head.factor: must be >= 0` means the supplied value is outside the declared bound. Correct the value or intentionally change the bound.
- `example.head: specify placebo or explain placebo_note` means an edit has no control recipe. Supply a callable, `random_direction`, `shuffle` for a route, or `placebo=None` with a meaningful note. Missing placebos prevent benefit claims.

Checkers verify restoration, exact replies and logits, neutral settings and metered cost. The fingerprint includes dtypes because a diagnostic in the research code once cast a model to another precision and back, left one buffer in the wrong dtype, and changed 2% of later replies. Restoring values alone would have missed that defect.

## Remove an activation component

```python
# tested
from agentic_model_editing import tool
@tool("example.project", "1-A", kind="edit", placebo="random_direction",
      neutral={"vector": [0.] * 12}, example={"vector": [1.] + [0.] * 11})
def project(subject, vector: list[float], layer: int = 1):
    """Remove each activation's component along the unit vector."""
    return subject.edit_residual(layer, "project_out", vector)
from agentic_model_editing.checks import check_tool
check_tool(project).assert_ok()
```

This operation depends on each activation. `add`, `project_out`, `scale_along` and
`clamp_along` are available on both backends; see [the reference](reference.md).
Use `ame run --plugin my_tool.py --policy '[{"tool":"my.tool","args":{}}]'`
to run a new tool through the fixed controller. Calling an edit tool through a
session produces a plain policy step, while the tool implementation returns an Edit.

A callable placebo receives `(args, rng, info)`, with n_layers, n_heads and d_model
in info. It makes one seeded draw; the actual policy and seed are stored in the result.
Edit-tool costs are charged each time the session constructs the edit during an
evaluation, including the edit and placebo referee arms. Tools see a read-only meter.

## Contribution checklist

- Run `ame check my.tool --plugin my_tool.py` (substitute your tool's name and file).
- Run `python -m unittest discover -s tests -t .` for regression evidence.
- Run `make check` for compilation, CPU tests, documentation and catalogue checks. It needs only the standard
  library. A check it cannot make is printed as a line starting with `SKIP`, with the reason, and listed again
  at the end beside the count of skipped tests for each reason.
- If you changed an image or what it is drawn from (its data, its script, the palette), install
  `assets/REQUIREMENTS-figures.txt` and draw it again with its script; that writes the image and its entry in
  `assets/drawn_record.json` together. `make check` hashes the recorded inputs and images
  (`python assets/drawn_record.py --check`, no plotting library), so a change without a redraw fails it. The
  redraw checks are `python related_work/render_map.py --check` (part of `make check`, printed as `SKIP` without
  the libraries), `python assets/make_overview.py --check`, `python analysis/make_figures.py --check` and
  `python assets/make_sketches.py --check` (which also needs the sketch font). They compare bytes only where
  the images were drawn; `docs/testing.md` gives their exit codes.
- Run `make test-torch` if the change affects model execution and the optional dependencies are installed.
- Run `python scripts/generate_catalogue.py --check` to verify component documentation.
- Run `python -m unittest tests.docs.test_upkeep` to verify version, boundaries and public API documentation.
- Run `ame report RUN_DIRECTORY` to validate any result you submit.
