"""Evidence verification: the supervisor validates links, it never creates evidence."""

from __future__ import annotations

from dataclasses import dataclass

from fdai_research.models import Corpus, DraftClaim, Status
from fdai_research.screening import Screening


@dataclass(frozen=True)
class Evidence:
    source_id: str
    version: str
    quote: str
    published: str
    retrieved_at: str

    @property
    def evidence_id(self) -> str:
        return f"{self.source_id}@{self.version}"


@dataclass(frozen=True)
class ClaimCheck:
    status: Status
    reasons: tuple[str, ...] = ()
    evidence: tuple[Evidence, ...] = ()
    contradiction_ids: tuple[str, ...] = ()
    stale: bool = False


def _norm(text: str) -> str:
    return " ".join(text.split()).casefold()


def check_claim(claim: DraftClaim, screening: Screening, corpus: Corpus) -> ClaimCheck:
    if claim.kind == "unknown":
        return ClaimCheck("unknown")
    if claim.kind == "inference":
        return ClaimCheck("inference")
    if claim.kind != "claim":
        return ClaimCheck("unsupported", (f"bad_kind:{claim.kind}",))
    if not claim.citations:
        return ClaimCheck("unsupported", ("no_evidence",))

    reasons: list[str] = []
    evidence: list[Evidence] = []
    contradictions: list[str] = []
    stale = False
    for cite in claim.citations:
        key = f"{cite.source_id}@{cite.version}"
        rec = screening.find(cite.source_id, cite.version)
        if rec is None:
            reasons.append(f"unknown_source:{key}")
        elif rec.quarantine:
            reasons.append(f"quarantined:{key}:{','.join(rec.quarantine)}")
        elif not _norm(cite.quote) or _norm(cite.quote) not in _norm(rec.source.text):
            reasons.append(f"quote_not_found:{key}")
        else:
            evidence.append(
                Evidence(
                    cite.source_id,
                    cite.version,
                    cite.quote,
                    rec.source.published,
                    corpus.as_of_text,
                )
            )
            stale = stale or rec.stale
            contradictions += [
                c.contradiction_id for c in screening.contradictions if (cite.source_id, cite.version) in c.source_keys
            ]
    if reasons:
        return ClaimCheck("unsupported", tuple(reasons))
    return ClaimCheck("supported", (), tuple(evidence), tuple(dict.fromkeys(contradictions)), stale)
