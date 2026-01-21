.PHONY: install dev test lint build clean help

VENV := .venv
PYTHON := $(VENV)/bin/python
PIP := $(VENV)/bin/pip

help:
	@echo "Available targets:"
	@echo "  install  - Create venv and install package"
	@echo "  dev      - Install with dev dependencies"
	@echo "  test     - Run pytest"
	@echo "  lint     - Run ruff check and format"
	@echo "  build    - Build wheel"
	@echo "  clean    - Remove build artifacts"

$(VENV):
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip

install: $(VENV)
	$(PIP) install -e .

dev: $(VENV)
	$(PIP) install -e ".[dev]"

test: dev
	$(VENV)/bin/pytest tests/ -v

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
	rm -rf $(VENV) build/ dist/ *.egg-info .pytest_cache .ruff_cache
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null; exit 0
