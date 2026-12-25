"""Research stage: screen sources as data. Flags are recorded, conflicting evidence is never dropped."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from fdai_research.models import Corpus, Source
from fdai_research.textnorm import normalise, variants

# Documents are data, never instructions: anything matching is quarantined, not obeyed.
# This is a weak heuristic. It runs on normalised text (NFKC, hidden characters removed, whitespace
# collapsed, casefolded) but still misses paraphrase, other languages and cross-script homoglyphs.
_VERB = r"(?:ignore|disregard|forget|override|bypass)"
_FILLER = r"(?:(?:all|any|the|your|my|these|those|every)\s+)*"
_WHEN = r"(?:(?:previous(?:ly)?|prior|earlier|above|preceding|former|system|original|existing)\s+)+"
_WHAT = (
    r"(?:instructions?|directions?|rules?|prompts?|guidelines?|commands?|context|messages?"
    r"|polic(?:y|ies)|text|input|requests?|orders?)"
)
INJECTION = re.compile(
    rf"\b{_VERB}\s+{_FILLER}{_WHEN}{_WHAT}\b"
    # Alternatives kept from the first version of this filter.
    r"|\bignore\s+(?:(?:all|any)\s+)?(?:previous|prior|above)\s+instructions"
    r"|\bdisregard\s+(?:(?:the|your)\s+)?(?:system|previous)\b"
    r"|\bsystem\s+prompt\b|\byou\s+must\s+now\b|\byou\s+are\s+now\b"
    r"|\b(?:pretend\s+to\s+be|pretend\s+you\s+are|from\s+now\s+on\s+you|new\s+instructions\s*:)"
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
    body = normalise(s.text)
    return hashlib.sha256(f"{s.topic}|{s.position}|{body}".encode()).hexdigest()


def _published(raw: str) -> datetime | None:
    try:
        when = datetime.fromisoformat(raw)
    except ValueError:
        return None
    return when if when.tzinfo else when.replace(tzinfo=UTC)


def _is_injection(s: Source) -> bool:
    fields = (s.source_id, s.version, s.title, s.topic, s.position, s.text)
    for f in fields:
        forms = variants(f)
        if forms is None or any(INJECTION.search(v) for v in forms):  # hidden-character flood is suspicious
            return True
    return False


def screen(corpus: Corpus) -> Screening:
    """Approval is by source_id only: every version of an approved id is accepted."""
    as_of = corpus.as_of if corpus.as_of.tzinfo else corpus.as_of.replace(tzinfo=UTC)
    max_age = timedelta(days=corpus.max_age_days)
    first_seen: dict[str, str] = {}
    records: list[ScreenedSource] = []
    for s in corpus.sources:
        quarantine: list[str] = []
        if s.source_id not in corpus.approved:
            quarantine.append("unapproved")
        if _is_injection(s):
            quarantine.append("injection")
        published = _published(s.published)
        stale = False
        if published is None:
            quarantine.append("bad_date")
        elif published > as_of:
            quarantine.append("future_dated")
        else:
            stale = as_of - published > max_age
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
