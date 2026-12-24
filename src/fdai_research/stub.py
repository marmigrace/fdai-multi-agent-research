"""Deterministic stub model: replays scripted drafts. Not a language model."""

from __future__ import annotations

from fdai_research.models import DraftClaim, Source, Task
from fdai_research.ports import ModelUnavailable


class StubModel:
    def __init__(self, task: Task) -> None:
        self._failures_left = task.transient_failures
        self.seen_source_ids: list[tuple[str, ...]] = []

    def draft(self, task: Task, sources: tuple[Source, ...], round_index: int) -> tuple[DraftClaim, ...]:
        if self._failures_left > 0:
            self._failures_left -= 1
            raise ModelUnavailable("scripted transient failure")
        self.seen_source_ids.append(tuple(s.source_id for s in sources))
        rounds = task.drafts
        return rounds[min(round_index, len(rounds) - 1)]
