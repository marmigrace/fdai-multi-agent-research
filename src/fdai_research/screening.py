"""Research stage: screen sources as data. Flags are recorded, conflicting evidence is never dropped."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import UTC, datetime

from fdai_research.models import Corpus, Source

# Documents are data, never instructions: anything matching is quarantined, not obeyed.
INJECTION = re.compile(
    r"ignore (all |any )?(previous|prior|above) instructions|disregard (the |your )?(system|previous)"
    r"|system prompt|you must now",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ScreenedSource:
    source: Source
    quarantine: tuple[str, ...]
    stale: bool
    duplicate_of: str | None

    @property
    def key(self) -> str:
        return f"{self.source.source_id}@{self.source.version}"


@dataclass(frozen=True)
class Contradiction:
    contradiction_id: str
    topic: str
    source_keys: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class Screening:
    records: tuple[ScreenedSource, ...]
    contradictions: tuple[Contradiction, ...]

    def find(self, source_id: str, version: str) -> ScreenedSource | None:
        for r in self.records:
            if (r.source.source_id, r.source.version) == (source_id, version):
                return r
        return None

    def record(self, source_id: str, version: str) -> ScreenedSource:
        found = self.find(source_id, version)
        if found is None:
            raise KeyError(f"{source_id}@{version}")
        return found

    def citeable(self) -> tuple[Source, ...]:
        return tuple(r.source for r in self.records if not r.quarantine)


def _fingerprint(s: Source) -> str:
    body = " ".join(s.text.split()).casefold()
    return hashlib.sha256(f"{s.topic}|{s.position}|{body}".encode()).hexdigest()


def screen(corpus: Corpus) -> Screening:
    as_of = corpus.as_of if corpus.as_of.tzinfo else corpus.as_of.replace(tzinfo=UTC)
    first_seen: dict[str, str] = {}
    records: list[ScreenedSource] = []
    for s in corpus.sources:
        quarantine: list[str] = []
        if s.source_id not in corpus.approved:
            quarantine.append("unapproved")
        if INJECTION.search(s.text):
            quarantine.append("injection")
        published = datetime.fromisoformat(s.published).replace(tzinfo=UTC)
        stale = (as_of - published).days > corpus.max_age_days
        dup: str | None = None
        if not quarantine:
            dup = first_seen.setdefault(_fingerprint(s), s.source_id)
            dup = None if dup == s.source_id else dup
        records.append(ScreenedSource(s, tuple(quarantine), stale, dup))

    by_topic: dict[str, list[ScreenedSource]] = {}
    for r in records:
        if not r.quarantine and r.duplicate_of is None:
            by_topic.setdefault(r.source.topic, []).append(r)
    contradictions = tuple(
        Contradiction(
            f"contradiction:{topic}",
            topic,
            tuple((r.source.source_id, r.source.version) for r in rs),
        )
        for topic, rs in by_topic.items()
        if len({r.source.position for r in rs}) > 1
    )
    return Screening(tuple(records), contradictions)
