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
	@echo "Sample outputs:"
	@if command -v timg >/dev/null 2>&1 && command -v magick >/dev/null 2>&1; then \
		if [ -n "$$KITTY_WINDOW_ID" ] || [ "$$TERM_PROGRAM" = "WezTerm" ] || [ "$$TERM_PROGRAM" = "iTerm.app" ]; then \
			for svg in $$(find $(TEST_OUTPUT) -path "*varied_images*/*.svg" -type f 2>/dev/null); do \
				echo "$$svg:"; \
				if ! magick "$$svg" png:- 2>/dev/null | timg - 2>/dev/null; then \
					echo "(display failed)"; \
				fi; \
			done; \
		else \
			echo "Visual output requires Kitty/WezTerm/iTerm2. Outputs saved to $(TEST_OUTPUT)/"; \
			find $(TEST_OUTPUT) -path "*varied_images*/*.svg" -type f 2>/dev/null; \
		fi; \
	else \
		echo "Install timg and imagemagick for visual output: brew install timg imagemagick"; \
		echo "Outputs saved to $(TEST_OUTPUT)/"; \
	fi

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
