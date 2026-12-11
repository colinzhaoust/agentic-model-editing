# Contributing

Propose a component as a plugin first. Start with `ame new tool my.tool`, run its
checker, and show one small experiment with the control arms. Keep the component
outside the package until its interface, placebo and evidence are reviewable.
Describe the concrete problem and include commands that reproduce the change.

Before proposing a change:

- Run `ame check my.tool --plugin my_tool.py` (substitute your component name).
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

We decline components that cannot state a placebo or explain why none exists,
results without the controls, and result-changing component edits without a
major component version bump. A new component needs all the docstring sections
shown in `docs/catalogue.md`, typed parameters, and a regression test that would
fail before the change. Do not add model downloads to the CPU test suite.

Who decides: the maintainers listed in the repository. A plugin needs nobody's yes, because it
lives in your own package. A change to the package gets a yes when its checker and `make check`
pass, its evidence includes the control arms, and one maintainer has reviewed it; a change to
the core interface (`subject`, `session`, `registry`, the result record) starts as an issue.

AI-assisted contributions use the same bar. The contributor owns the result:
read the diff, run the stated commands, disclose checks that were not run, and
never present generated or synthetic measurements as real-model evidence.
