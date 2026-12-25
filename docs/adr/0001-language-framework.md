# ADR 0001: Language and orchestration
Status: Proposed. Python 3.12 standard library only for the first slice: frozen `dataclasses`, `typing.Protocol` ports, no runtime dependencies, and a deterministic stub model. Domain logic and source verification remain independently testable. FastAPI, LangGraph and Pydantic are documented later options, not current choices.

**Amended 2026-12-26.** The original decision named Python 3.12/FastAPI/LangGraph with typed state and structured outputs. The first slice (FDAI-08) was merged with plain Python instead. This amendment records that choice and the reason for it.

- **Why the stdlib:** the slice has no real model, no service boundary and no graph runtime to host. A framework would add dependencies without changing any result, and the supervisor's bounded transitions are plain code that tests directly.
- **Runtime:** Python 3.12 standard library only (`dataclasses`, `typing.Protocol`, `json`, `hashlib`, `re`, `unicodedata`). `pyproject.toml` keeps `dependencies = []`.
- **Model access:** a scripted stub behind `ModelPort` (`src/fdai_research/ports.py`). No model SDK is used.
- **Deferred options:** FastAPI (HTTP service boundary), LangGraph (graph runtime, only if transitions outgrow the explicit supervisor loop) and Pydantic (runtime validation at untrusted boundaries, once real model output or external input exists). Each one is adopted only with a new ADR or amendment and the approval that `AGENTS.md` requires for any new third-party dependency.

Consequences:

- Fewer moving parts. Runtime dependencies are zero, so there is no runtime supply chain to audit. `pip-audit` still covers the pinned dev tools.
- Typed boundaries are hand-written dataclasses and explicit checks, not schema validation. Fixture loading uses `json` with a `cast`, and that is safe only because the fixtures are synthetic, reviewed and pinned by a test. Untrusted input would need validation before this slice takes it.
- No HTTP API, persistence or orchestration framework exists yet. Those choices stay with ADR 0002 and later ADRs.
- Structured outputs from a real model are not exercised. The stub's scripted drafts are the only model output the code has seen.
