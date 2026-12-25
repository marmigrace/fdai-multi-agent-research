SHELL := /bin/bash
.PHONY: bootstrap lint typecheck test eval up down security-scan
bootstrap:
	uv sync --all-extras
lint:
	uv run ruff check .
typecheck:
	uv run mypy src
test:
	uv run pytest tests/unit tests/contract
eval:
	uv run pytest tests/evals
up:
	docker compose up --build
down:
	docker compose down --remove-orphans
security-scan:
	uv run pip-audit
.PHONY: compare
compare:
	PYTHONPATH=src uv run python -m fdai_research.compare --write
