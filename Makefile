PYTHON ?= python3
export PYTHONPATH := $(CURDIR)/src:$(CURDIR)
export PYTHONDONTWRITEBYTECODE := 1
export PIP_NO_INDEX := 1
export HF_HUB_OFFLINE := 1
export TRANSFORMERS_OFFLINE := 1

.PHONY: check compile cpu-test docs-test research-check check-install test-torch docs-check
check:
	$(PYTHON) scripts/check.py

compile:
	@cache=$$(mktemp -d); trap 'rm -rf "$$cache"' EXIT; PYTHONPYCACHEPREFIX="$$cache" $(PYTHON) -m compileall -q src tests examples scripts benchmarks

cpu-test:
	AME_TEST_TIER=stdlib $(PYTHON) -m unittest discover -s tests -t .

docs-test:
	AME_TEST_TIER=stdlib $(PYTHON) scripts/docs_test.py
	@# Covers tests.docs (including README) and tests.space console transcripts.

research-check:
	$(PYTHON) related_work/lint.py
	$(PYTHON) related_work/render.py --check
	$(PYTHON) related_work/render_map.py --check
	$(PYTHON) space/render_map_page.py --check
	$(PYTHON) space/render_methods.py --check

docs-check:
	$(PYTHON) scripts/generate_benchmarks.py --check
	$(PYTHON) scripts/generate_reference.py --check
	$(PYTHON) scripts/generate_catalogue.py --check
	$(PYTHON) scripts/generate_models.py --check
	$(PYTHON) scripts/generate_tour.py --check
	$(PYTHON) scripts/generate_upkeep.py --check
	$(PYTHON) examples/opening_case/generate.py --check
	$(PYTHON) assets/drawn_record.py --check

test-torch:
	$(PYTHON) -c "import torch, transformers, tokenizers"
	AME_TEST_TIER=torch $(PYTHON) -m unittest discover -s tests/backends -t .

check-install:
	AME_TEST_TIER=install $(PYTHON) -m unittest tests.cli.test_framework_packaging
