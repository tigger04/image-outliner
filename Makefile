.PHONY: install dev test lint build clean release help

VENV := .venv
PYTHON := $(VENV)/bin/python
PIP := $(VENV)/bin/pip
TEST_OUTPUT := ./test-output

help:
	@echo "Available targets:"
	@echo "  install  - Create venv and install package"
	@echo "  dev      - Install with dev dependencies"
	@echo "  test     - Run pytest and display sample outputs"
	@echo "  lint     - Run ruff check and format"
	@echo "  build    - Build wheel"
	@echo "  release  - Create a new release (VERSION=x.y.z)"
	@echo "  clean    - Remove build artifacts"

$(VENV):
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip

install: $(VENV)
	$(PIP) install -e .

dev: $(VENV)
	$(PIP) install -e ".[dev]"

test: dev
	@mkdir -p $(TEST_OUTPUT)
	$(VENV)/bin/pytest tests/ -v --basetemp=$(TEST_OUTPUT)
	@echo ""
	@$(PYTHON) -c "from outline.report import generate_report, open_in_browser; \
		from pathlib import Path; \
		svgs = [f for f in Path('$(TEST_OUTPUT)').rglob('*.svg') if 'test_e2e' in str(f)]; \
		print(f'Found {len(svgs)} SVG files from e2e tests'); \
		p = generate_report(Path('$(TEST_OUTPUT)'), svgs) if svgs else None; \
		print(f'HTML report: {p}') if p else None; \
		open_in_browser(p) if p else None"

lint: dev
	$(VENV)/bin/ruff check outline/ tests/
	$(VENV)/bin/ruff format --check outline/ tests/

lint-fix: dev
	$(VENV)/bin/ruff check --fix outline/ tests/
	$(VENV)/bin/ruff format outline/ tests/

build: clean $(VENV)
	$(PIP) install build
	$(PYTHON) -m build

clean:
	rm -rf $(VENV) build/ dist/ *.egg-info .pytest_cache .ruff_cache $(TEST_OUTPUT)
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null; exit 0

release:
	@./scripts/release.sh $(VERSION)
