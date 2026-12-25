# Repository instructions

Read [AGENTS.md](../AGENTS.md) first, starting with its Start here section.

Review architecture, schemas, ADRs and threat model before writing application code. Use Python 3.12 with the standard library only in this slice, plus `uv`, Ruff, mypy and pytest; LangGraph, FastAPI, PostgreSQL and OpenTelemetry are later slices (see the ADRs). Use structured outputs. Keep research, analysis, verification, report and supervisor roles typed and bounded; supervisor controls transitions/iteration but does not create evidence.

Store sources, evidence items, claims, links, contradictions, runs, and report versions separately. Material claims require source evidence or an explicit inference label. Deduplicate sources and retain contradictions. Agents cannot invent citations or treat another agent statement as source. Configure maximum rounds, model calls, duration and cost. Build a single-agent baseline with same model/source set; compare quality, unsupported claims, latency, tokens/cost, and human preference.