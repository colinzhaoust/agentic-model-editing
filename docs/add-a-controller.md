# Add a controller

```python
# tested
from agentic_model_editing import controller, BudgetExceeded
@controller("example.search", version="1-A")
def search(session):
    """Use head ablation only when it improves dev."""
    best = []
    try:
        baseline = session.evaluate([])["mean"]
        candidate = [{"tool": "head.scale", "args": {}}]
        if session.evaluate(candidate)["mean"] > baseline:
            best = candidate
    except BudgetExceeded:
        pass
    session.commit(best)
    session.confirm()
from agentic_model_editing.checks import check_controller
check_controller(search).assert_ok()
```

Save it in a file and run `ame check path/to/file.py`. `ame new controller my.search` includes a test. The checker runs habit and clean tasks at a five-pass search budget twice to check reproducibility. Identity is a valid answer. Keep it on score ties.

A controller receives only a Session. `session.tools("read.residual", prompts=[...], layer=1)` reads the model. `session.problem.items_by_split["practice"]` supplies training items, and `session.evaluate(policy)` scores dev. A refused operation runs no model calls if its declared cost exceeds the remaining budget. Commit the best evaluated candidate before confirming.

Three common mistakes:

- `need 2 passes; only 1 remain; use fewer candidates or increase budget` means a read cannot fit. Catch `BudgetExceeded` and commit the best policy so far.
- `confirm split is sealed; use session.commit() then session.confirm()` means the search tried to inspect confirmation data. Use practice or dev; a caught violation still invalidates the session.
- `session is closed after confirmation; start a new run` means something was called after confirm. Make confirmation the last operation.

`grid.steer` searches a practice contrast over layers and doses. `grid.route` fits a variance-standardized difference-of-means probe on practice, then tries dev thresholds between two supplied policies. Defaults are adapted to the toy data fields. Pass explicit layer ranges when a real model has fewer layers. `external` is driven by the server; an unattended external run explicitly chooses identity. `replay` re-executes recorded actions and rejects mismatched measurements.

## Contribution checklist

- Run `ame check my.search --plugin my_search.py` (substitute your controller's name and file).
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
