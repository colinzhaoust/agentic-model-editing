# For coding agents

## Using this library

- What it is: a controller (you, or a script) inspects a language model through tools and commits one test-time
  edit; a referee compares it with the unedited model, a placebo and the best prompt on sealed questions.
- Install from a clone: `pip install -e .` (no dependencies; `pip install -e '.[hf]'` for real models).
- First run, no GPU: `ame run --problem toy.habit --controller grid.route --out run-one`.
- To act as the controller yourself: `ame session start --problem toy.habit --out DIR`, then read `DIR/TASK.md`.
- To add a component: `ame new tool my.tool`, then `ame check my_tool.py`.
- Index of the documentation: `llms.txt`; every command: `ame --help`; every built-in: `ame list`.

## Working in this repository

- Use Python 3.9+ and standard-library-only core code.
- Run `make check`; it compiles, runs the CPU suite and checks generated docs.
- Run `make test-torch` for tiny random-model tests when dependencies exist.
- Never download data or models while implementing or testing offline work.
- Add a test that fails for the behavior being fixed.
- Add components as plugins first; see CONTRIBUTING.md.
- Put graders, tools, problems, controllers and referees in their own packages.
- Keep tests in the matching tests/ subdirectory; retain tests/test_related_work.py.
- Core imports must not depend on built-in component packages.
- Keep model libraries behind optional backend construction.
- Keep functions near 60 lines; name meaningful steps without extra layers.
- Every module needs a purpose and a next-reading pointer.
- Component docs live in function docstrings with catalogue headings.
- Run `python scripts/generate_catalogue.py` after changing component docs.
- Run `python scripts/generate_reference.py` after changing the public API.
- Run `python scripts/generate_models.py` after adding measured check records.
- Bump the component version when results change; update CHANGELOG.md.
- Check data hashes before any pass; preserve group boundaries and sealed splits.
- Trials cannot claim. Missing controls must stay visible.
- Save honest counts, exact commands and checks that were not run.
- Do not add personal names, account names, host names or home paths.
- Never edit a generated page by hand: change its source and rerun its generator.
- Change the post (FINDINGS.md) and its figures only together with the records and scripts they come from.
