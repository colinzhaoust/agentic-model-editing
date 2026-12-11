# Add a grader

A grader turns one item and one generated reply into a credit between zero and one. Keep the scoring rule independent of which controller produced the reply.

```python
# tested
from agentic_model_editing import grader, Item, Reply
from agentic_model_editing.checks import check_grader

@grader('example.grade', version='1-A')
def grade(item, reply):
    """Credit an exact answer, ignoring surrounding whitespace."""
    return float(reply.text.strip() == str(item.gold))

check_grader(grade).assert_ok()
print(grade(Item('one', 'one', {}, gold='B'), Reply('B')))
```

```text
1.0
```

Save this as `grader.py` and run `ame check example.grade --plugin grader.py`. Use `"grader": "example.grade"` in a [problem manifest](add-a-problem.md) and load the plugin with `ame run --plugin grader.py --problem-file data/problem.json`. A grader with typed options takes `{"name": "example.grade", "args": {...}}` in the manifest. `ame new grader my.grader` supplies a working plugin and a unittest.

`check_grader` exercises empty replies, aliases, contradictions, unfinished answers and repeated scoring. It checks finite bounded values and determinism. It cannot establish whether the rule agrees with people; add task-specific cases under `tests/graders/` and publish disagreements.

The three likeliest mistakes:

- Returning a Boolean or an unbounded model score violates the numeric credit contract. Return a finite float in `[0, 1]`.
- Looking only for an answer substring can credit a refusal or negation. Test whole answer lines and rejection phrases.
- Changing a grader while comparing with a stored run changes the target. Bump its component version and retain the original rule for parity checks.

For answers that are one number, the built-in [math.final_number](builtins/math.final_number.md) reads the last boxed answer, else the last stated answer, else the last number after any thinking block, and gives no credit to a reply that was cut off.

The built-in [answer_line_alias](builtins/answer_line_alias.md) deliberately preserves the reference grader's known limit: it sometimes credits an alias named inside a refusal. Its page gives the two observed cluster examples and explains why they receive credit. Passing its checker establishes a stable rule, not semantic correctness.

## Contribution checklist

- Run `ame check my.grader --plugin my_grader.py` (substitute your grader's name and file).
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
