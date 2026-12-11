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

`make check` passes on the standard library alone, and it does check that the committed images are up to date.
Every drawing script, when it writes its images, also writes an entry in `assets/drawn_record.json`: the hash of
each input (the data, the script, the modules the picture depends on), the hash of each image, and where they
were drawn. `python assets/drawn_record.py --check` hashes those files again; it needs no plotting library and
is part of `make check`. A changed number, a changed script (a comment included) or a replaced image fails it
until the images are drawn again.

Drawing an image again and comparing bytes says more, but only where the image was drawn. The libraries are
pinned in [`assets/REQUIREMENTS-figures.txt`](../assets/REQUIREMENTS-figures.txt) (matplotlib, numpy, Pillow);
even with the same versions, a matplotlib built with another FreeType measures text about a pixel differently,
and every file then differs although nothing changed (measured 2026-12-10: a system FreeType 2.11.0 on macOS
against the 2.6.1 that the Linux wheel carries). So a script's `--check` reads the record first, then draws:

Where it runs | What `--check` does | Exit
--- | --- | ---
anywhere | an input or an image no longer has its recorded hash, or the lists differ from the record | 1 stale
where the images were drawn | draws again and compares bytes | 0 up to date, 1 stale
another machine, pinned libraries | draws again (so the script is shown to run), reports the byte differences, prints `OK by the record` | 0
another machine, other library versions or font, and the bytes differ | prints `NOT COMPARABLE` | 3
no plotting library | prints `NOT DRAWN` | 4

Check | In `make check` | Also needs
--- | --- | ---
`python assets/drawn_record.py --check` (the record of all four) | yes | nothing
`python related_work/render_map.py --check` (the map, `assets/map/`) | yes, as SKIP on exit 3 or 4 | the figure libraries
`python assets/make_overview.py --check` (`assets/overview.png`) | no | the figure libraries
`python analysis/make_figures.py --check` (`figures/`) | no | the figure libraries
`python assets/make_sketches.py --check` (`assets/sketches/`) | no | the figure libraries and the sketch font named in the requirements file, which is not shipped

For exit 3 or 4 of the map command `scripts/check.py` prints a line that starts with `SKIP` and gives the
reason, counts the stage as passed, and repeats the line at the end of its output. `make research-check` runs
the map command directly, without the SKIP rule, so it needs the libraries. To run all four redraws:

```bash
python -m pip install -r assets/REQUIREMENTS-figures.txt
python related_work/render_map.py --check && python assets/make_overview.py --check
python analysis/make_figures.py --check && python assets/make_sketches.py --check
```

After changing a number, a script or a picture, draw again with the same script without `--check`; that writes
the images and the record together. Where the images were drawn, a change that does not touch the picture gives
the same bytes and only the record changes. Elsewhere every image changes by a pixel or so and the record names
the new place; that is a correct state, only a larger diff.

The CI file has a second job, `figures`, that installs the pinned libraries and runs the first three redraws.
It runs on Linux and the committed images were drawn on macOS, so it passes by the record and shows that the
scripts still draw.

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
