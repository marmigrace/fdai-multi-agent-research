# Solution overview

## Goal and comparison
Create cited research/architecture reports and measure whether multi-agent orchestration improves results over a single-agent baseline on identical tasks, models and source sets.

## Graph
Deterministic supervisor controls research -> analysis -> verification -> report states. Research agent retrieves approved sources and records quotations/date; analysis compares options and creates candidate claims; verification links claims to evidence and flags stale/conflicting material; report emits citations, assumptions and unresolved questions. Supervisor controls transitions/limits and does not create evidence.

## Data and safety
Persist source, evidence item, claim, claim-evidence link, contradiction, agent run and report version separately. Typed state only. Material claims require evidence or inference label. Deduplicate sources while retaining contradictory evidence. Bound rounds/calls/cost. Optional RAG/evaluation integrations use documented APIs.