# Local checks, the same as the CI:  make check   (Linux and macOS; on Windows use scripts\check.ps1)
PYTHON ?= python3
.PHONY: check lint test
check: lint test
lint:
	$(PYTHON) -m ruff check .
test:
	$(PYTHON) -m pytest -q --cov --cov-report=term --cov-fail-under=90
