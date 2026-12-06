# Testing and module boundaries

Run `make check` for all standard-library checks, including the toy model,
generated pages and source boundaries. Bytecode compilation uses a temporary prefix;
no __pycache__ folders are written into the tree. No check needs the network.
Optional dependencies are not imported by this tier even if they are installed: the tests of the
research fit recipes run on lists, and the one test that compares the numpy path with the list
path is skipped here (run `python -m unittest tests.tools.test_fit_research` without
`AME_TEST_TIER=stdlib` on a machine with numpy).

Tier | Command | What it may load
--- | --- | ---
Pure core | `python -m unittest discover -s tests/core -t .` | Standard library; some core integration fixtures use the toy model.
Toy and CLI | `make check` | Standard library and the toy model.
Offline installation | `make check-install` | Local setuptools and wheel; pip uses --no-index, --no-deps and --no-build-isolation.
Tiny torch | `make test-torch` | torch, transformers, tokenizers; in-memory tiny random models (a GPT-2, and a Llama for weight edits, sampling and template switches), no downloads.
Real model | `ame doctor --model MODEL_DIR` and the stored replay | An existing local model; never in CI.

Tests mirror the package: core, tools, problems, referees, controllers, backends,
graders, cli, docs and examples. `tests/test_related_work.py` remains at its original path.
The pure syntax and docs checks need no model; toy integration checks live beside
the module they exercise. Backends also contain standard-library contract tests.

Core size: 2219 lines, counted as physical source lines including comments and docstrings.
The core files are `params.py`, `subject.py`, `problem_types.py`, `registry.py`,
`policy.py`, `session.py`, `stats.py`, `manifest.py` and `checkpoint.py`.
They import no built-in component or backend packages. The package root wires a discovery callback into the registry; the registry
has no built-in package names. `runner.py`, `cli.py`
and `checks.py` compose the core with registered backends; they are outside this count.
The boundary test checks explicit imports, public exports and exact equality with the stated size.
`python scripts/generate_upkeep.py` updates this count and the measured sections of the model and replay guides.

`make docs-test` runs `tests/docs` and `tests/space`: every block marked `# tested` in `docs/`, the console transcripts of the pages under `space/`, and the shell examples of `README.md`, each compared with the output shown beside it. README comparisons allow only run-directory paths and its stated ellipses; they do not round numbers or reorder JSON. Each README block runs in an empty temporary folder; `examples/` and `benchmarks/` are linked into it, because the README runs the commands that name them from the clone. Examples that need a local model or a network install are skipped, and the skip says why; `tests/docs/test_commands.py` still parses every `ame` command of those blocks with the real argument parser, so an option that does not exist fails there. An example whose shown output is stale fails until the page is corrected.

`make check` prints a summary for compile, CPU tests, docs-test, docs-check and research-check, and continues through later targets after a failure. It runs `python scripts/check.py`, which starts each stage's commands itself, so that script also works where `make` is not available. No test writes into the repository: runs go to temporary folders, and a test fails if one is started without an output folder. Generated pages are reproducible with `make docs-check`. CI runs `make check`
on Python 3.9 and 3.12, on CPU. Local results are not a claim that CI or a GPU run
has already succeeded.

## Checks that need the figure libraries

`make check` passes on the standard library alone. One of its commands redraws a committed image and compares
bytes, which only means something with the libraries the image was drawn with; they are pinned in
[`assets/REQUIREMENTS-figures.txt`](../assets/REQUIREMENTS-figures.txt) (matplotlib, numpy, Pillow). Where they are
absent, or are other versions, `scripts/check.py` prints a line that starts with `SKIP` and gives the reason,
counts the stage as passed, and repeats the line at the end of its output. With the pinned libraries installed
the same command is a real check, and a stale image fails it.

Check | In `make check` | Also needs | Exit codes
--- | --- | --- | ---
`python related_work/render_map.py --check` (the map, `assets/map/`) | yes, as SKIP when it cannot run | nothing | 0 identical, 1 stale, 3 not comparable, 4 not drawn
`python assets/make_overview.py --check` (`assets/overview.png`) | no | nothing | the same
`python analysis/make_figures.py --check` (`figures/`) | no | nothing | the same
`python assets/make_sketches.py --check` (`assets/sketches/`) | no | the sketch font named in the requirements file, which is not shipped | the same

Exit 3 means the files differ and a library (or the font) is not the pinned one, so the difference says nothing
about the content; exit 4 means a plotting library could not be imported. `make research-check` runs the map
command directly, without the SKIP rule, so it needs the pinned libraries. To run all four:

```bash
python -m pip install -r assets/REQUIREMENTS-figures.txt
python related_work/render_map.py --check && python assets/make_overview.py --check
python analysis/make_figures.py --check && python assets/make_sketches.py --check
```

The CI file has a second job, `figures`, that installs the pinned libraries and runs the first three. It is
allowed to fail without failing the workflow: the workflow has never run, and the images were drawn on another
operating system, where the same versions may still place a pixel differently.

## Skipped tests

`scripts/check.py` ends with the tests it skipped, as a count per reason for each stage, under the line
`Not run, and why:`. The usual reasons are an optional library that the standard-library tier leaves out (run
`make test-torch` for those), a README command that needs a real model, and the install tier
(`make check-install`). The reasons reach the script through the file named in the environment variable
`AME_SKIP_REPORT`, which `tests/__init__.py` appends to; without the variable the test runner is untouched.

```console
# tested
ame check exact_match
```
