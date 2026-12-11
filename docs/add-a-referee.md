# Add a referee (a metric)

```python
# tested
from agentic_model_editing import referee
from agentic_model_editing.stats import compare_arms
@referee("example.metric", version="1-A")
def metric(arms, groups, seed: int = 0, score: str = "mean"):
    """Require all three paired improvements."""
    return compare_arms(arms, groups, seed, score)
from agentic_model_editing.checks import check_referee
check_referee(metric).assert_ok()
```

Save it in a file and run `ame check path/to/file.py`. `ame new referee my.metric` writes this starting point with a test. A referee receives `dict[str, Arm]` and an aligned group list. Each arm has scores and optional case labels. Return a `Verdict` (a JSON dictionary) containing means, comparisons, counts, case means and a boolean claim. You can add metric-specific fields. The runner owns the sealed controls and provenance.

## Read an arm, return a verdict

`arms` maps the four names `unedited`, `edit`, `placebo` and `best_prompt` to an `Arm`. Read an arm by attribute: `arm.scores` is one credit between 0 and 1 per sealed item, and `arm.cases` is the case label of each item in the same order (empty when the problem has no cases). `groups` gives each item's group, in that order too. The next referee keeps the three comparisons and adds a floor on the worst edited case; the lines after it call it on made-up scores and print the whole verdict:

```python
# tested
from agentic_model_editing import referee, Arm
from agentic_model_editing.stats import compare_arms

@referee("example.case_floor", version="1-A")
def case_floor(arms, groups, seed: int = 0, score: str = "mean", floor: float = 0.9):
    """Require the three paired improvements and a floor on the worst edited case."""
    verdict = compare_arms(arms, groups, seed, score)
    edit = arms["edit"]                      # an Arm: edit.scores and edit.cases, one entry per item
    by_case = {}
    for value, case in zip(edit.scores, edit.cases):
        by_case.setdefault(case, []).append(value)
    worst = min(sum(values) / len(values) for values in by_case.values())
    verdict["worst_case"] = worst            # an extra field; the report prints it
    if worst < floor:
        verdict["claim"] = False
        verdict["claim_refused"].append(f"worst edited case {worst:.3f} < floor {floor}")
    return verdict

groups = [f"g{i // 2}" for i in range(100)]
cases = ["hard" if i % 5 == 0 else "easy" for i in range(100)]
unedited = Arm([float(case == "easy") for case in cases], cases)
edit = Arm([float(i != 0) for i in range(100)], cases)
verdict = case_floor({"unedited": unedited, "edit": edit, "placebo": unedited, "best_prompt": unedited}, groups, floor=0.96)
from agentic_model_editing.display import human
for key, value in verdict.items():
    print(key + ":", human(value))
```

```text
means: {"best_prompt": 0.800, "edit": 0.990, "placebo": 0.800, "unedited": 0.800}
comparisons: {"best_prompt": {"difference": 0.190, "interval": [0.130, 0.250]}, "placebo": {"difference": 0.190, "interval": [0.130, 0.250]}, "unedited": {"difference": 0.190, "interval": [0.130, 0.250]}}
per_case: {"easy": {"best_prompt": 1.000, "edit": 1.000, "placebo": 1.000, "unedited": 1.000}, "hard": {"best_prompt": 0.000, "edit": 0.950, "placebo": 0.000, "unedited": 0.000}}
min_groups: 30
claim_refused: ["worst edited case 0.950 < floor 0.96"]
n_items: 100
n_groups: 50
claim: false
worst_case: 0.950
```

`means`, `comparisons` (a `difference` and a 95% `interval` for edit minus each other arm), `per_case`, `n_items`, `n_groups`, `min_groups`, `claim` and `claim_refused` come from `compare_arms`; `claim_refused` is a list of sentences, one per reason, and must not be empty when `claim` is false. `worst_case` is this referee's own field: `ame run` and `ame report` print every extra field on a line of its own.

Every typed parameter after `arms` and `groups` is an argument of the referee. Set one on the command line with `-R`, as `-P`, `-C` and `-S` do for the problem, the controller and the subject, or in a config file:

```console
ame run --plugin case_floor.py --referee example.case_floor -R floor=0.5 --problem toy.habit --controller grid.steer
```

```json
{"referee": {"name": "example.case_floor", "args": {"floor": 0.5}}}
```

The runner supplies `seed` and `score` itself when the referee declares them.

`paired.no_harm` composes the three comparisons with a lower-bound check for protected scores. With direct Python calls, pass `protected_edit` and `protected_unedited` arms with their own `groups` lists, or aligned to the main group list. In run configs, set `"referee": "paired.no_harm", "protected_problem": "toy.clean"` to evaluate the same policy on a separate protected problem; these passes are charged to the referee. Without these arms it checks no harm on confirm. A nonnegative interval is not proof of safety on unmeasured behavior.

Three common mistakes:

- `referee needs unedited, edit, placebo and best_prompt arms` means a control was omitted. Preserve all four arms.
- `paired arms and groups must have equal, nonzero lengths` means pairing was lost. Align the same items in every arm.
- `duplicating every item within its group must leave paired intervals unchanged` is a failed checker expectation. Resample groups, not individual rows. Use `paired_interval` to keep this rule consistent.

The standard helper uses 1,000 seeded bootstrap draws, whole groups sampled with replacement, and empirical 2.5% / 97.5% endpoints. Identical arms give exactly zero. New metrics must preserve the mandatory controls; change version N when the rule for comparing results changes.

## Contribution checklist

- Run `ame check my.metric --plugin my_metric.py` (substitute your referee's name and file).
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
