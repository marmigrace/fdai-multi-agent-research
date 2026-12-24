"""Adapter ports. Sibling repos are reached only through these, never re-implemented here.

ModelPort stands in for the AI gateway (FDAI-01). Source retrieval stands in for the RAG
service (FDAI-03): this slice reads the approved synthetic corpus and passes sources in.
Evaluation (FDAI-02) consumes the comparison output. No live adapter exists yet.
"""

from __future__ import annotations

from typing import Protocol

from fdai_research.models import DraftClaim, Source, Task


class ModelUnavailable(Exception):
    """Transient model failure; the supervisor may retry within its bounds."""


class ModelPort(Protocol):
    def draft(self, task: Task, sources: tuple[Source, ...], round_index: int) -> tuple[DraftClaim, ...]: ...
