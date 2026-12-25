"""Typed, immutable state passed between supervisor stages."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

Kind = Literal["claim", "inference", "unknown"]
Status = Literal["supported", "inference", "unknown", "unsupported", "unchecked"]
RunStatus = Literal["complete", "round_cap", "limit_reached", "failed_closed"]


@dataclass(frozen=True)
class Source:
    source_id: str
    version: str
    title: str
    published: str  # ISO date
    topic: str
    position: str
    text: str


@dataclass(frozen=True)
class Citation:
    source_id: str
    version: str
    quote: str


@dataclass(frozen=True)
class DraftClaim:
    claim_id: str
    text: str
    kind: Kind
    citations: tuple[Citation, ...]


@dataclass(frozen=True)
class Task:
    task_id: str
    question: str
    transient_failures: int
    drafts: tuple[tuple[DraftClaim, ...], ...]  # scripted stub output per round


@dataclass(frozen=True)
class Corpus:
    as_of: datetime
    as_of_text: str
    max_age_days: int
    approved: frozenset[str]
    sources: tuple[Source, ...]
    tasks: tuple[Task, ...]


@dataclass(frozen=True)
class Limits:
    """Shared by both strategies. Time is simulated model latency, not wall clock."""

    max_rounds: int = 2
    max_calls: int = 4
    max_retries: int = 1
    max_time_ms: int = 5000

    def __post_init__(self) -> None:
        if min(self.max_rounds, self.max_calls) < 1 or min(self.max_retries, self.max_time_ms) < 0:
            raise ValueError("limits must be positive (retries may be zero)")


@dataclass(frozen=True)
class Usage:
    calls: int = 0
    retries: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0  # simulated

    @property
    def cost_micro_usd(self) -> int:
        """Assumed illustrative rates: 1 and 3 micro-USD per input and output token."""
        return self.input_tokens + 3 * self.output_tokens
