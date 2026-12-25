# Local development runbook

The first slice compares a single pass, a single pass with the verifier and a staged supervisor on identical synthetic inputs, using a stub model. Use approved synthetic sources only. Before you share a report, inspect its claim-evidence links, contradictions, iteration limits and cost.

## Run the first slice (FDAI-08)

Setup: `uv sync --all-extras`. Run `python3 scripts/check.py` for every check, or `make lint typecheck test`.

Compare strategies: `make compare` regenerates [`docs/evals/single-vs-staged.md`](../evals/single-vs-staged.md). A test fails if the committed file differs from a fresh run. Everything is local: no network, no credentials, no spend.

Limits (`Limits` in `src/fdai_research/models.py`): rounds, model calls, retries and simulated time. Every strategy gets the same limits, except that the single pass with the verifier is held to one round.

Adapter ports in `src/fdai_research/ports.py` mark where the gateway, RAG and eval repos attach. Only the stub exists. Fixtures live in `fixtures/synthetic_research.json`; a test pins their SHA-256, so edit them only with review.
