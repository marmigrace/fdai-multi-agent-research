# Local development runbook

Proposal stage: use approved synthetic sources only. After implementation, run a bounded local research request and compare single-agent/multi-agent baselines with identical inputs. Inspect claim-evidence links, contradictions, iteration limits and cost before sharing reports.

## First slice (FDAI-08), implemented

Setup: `uv sync --all-extras`. Run `python3 scripts/check.py` for every check, or `make lint typecheck test`.

Compare strategies: `make compare` regenerates [`docs/evals/single-vs-staged.md`](../evals/single-vs-staged.md). A test fails if the committed file differs from a fresh run. Everything is local: no network, no credentials, no spend.

Limits (`Limits` in `src/fdai_research/models.py`): rounds, model calls, retries and simulated time. Both strategies get the same limits.

Adapter ports in `src/fdai_research/ports.py` mark where the gateway, RAG and eval repos attach. Only the stub exists. Fixtures live in `fixtures/synthetic_research.json`; a test pins their SHA-256, so edit them only with review.
