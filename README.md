# fdai-multi-agent-research

Controlled research and architecture analysis that compares evidence, verifies claims, and produces cited reports.

**Status:** Architecture and data-contract proposal; no agents implemented. Target organization `forward-deployed-ai-lab`; current owner `marmigrace`.

Use Python 3.12, FastAPI, LangGraph, PostgreSQL, structured outputs, OpenTelemetry, and optional RAG/evaluation adapters. Compare single-agent and multi-agent workflows on the same task/source set. Agents exchange typed state; another agent's statement is not source evidence. Review architecture, ADRs, contracts, threat model and milestones before implementation.