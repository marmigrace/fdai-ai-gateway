SHELL := /bin/bash
.PHONY: bootstrap lint typecheck test test-integration security-scan
bootstrap:
	uv sync --all-extras
lint:
	uv run ruff check .
typecheck:
	uv run mypy src
test:
	uv run pytest tests/unit tests/contract
test-integration:
	uv run pytest tests/integration
security-scan:
	uv run pip-audit