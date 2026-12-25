"""Evidence verification: the supervisor validates links, it never creates evidence."""

from __future__ import annotations

import re
from dataclasses import dataclass

from fdai_research.models import Corpus, DraftClaim, Status
from fdai_research.screening import Screening
from fdai_research.textnorm import normalise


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


MIN_QUOTE_CHARS = 12  # after normalisation; shorter quotes ("a", "per second") prove nothing
MIN_SHARED_TERMS = 2
MIN_SHARED_SHARE = 1 / 3
_STOP = frozenset(
    "a an the is are was were be been of to in on at by for and or not with within under per as it its this that "
    "than then from has have had can could do does".split()
)
_TERM = re.compile(r"\d+(?:\.\d+)?|[^\W_]+")
# A figure is a whole token with a digit in it, so 800K, v2, 8e5, .5 and 50% are not mistaken for 800, 2, 8, 5 or 50.
_FIGURE = re.compile(r"(?<![\w.,])[-+\u2212]?[.,]?\w+(?:[.,]\w+)*%?")
_THOUSANDS = re.compile(r"(?<=\d),(?=\d{3}(?!\d))")


def _terms(text: str) -> set[str]:
    return {t for t in _TERM.findall(normalise(text)) if t not in _STOP}


def _related(claim_text: str, quote: str) -> bool:
    """Quote relevance rule: it shares at least 2 content terms and a third of the claim's content terms.

    This only shows the quote is about the claim. It does not show the claim is true.
    """
    wanted = _terms(claim_text)
    shared = wanted & _terms(quote)
    return len(shared) >= MIN_SHARED_TERMS and len(shared) >= len(wanted) * MIN_SHARED_SHARE


def _figures(text: str) -> set[str]:
    found = _FIGURE.findall(normalise(text))
    return {_THOUSANDS.sub("", t) for t in found if any(ch.isdigit() for ch in t)}


def _contains(text: str, quote: str) -> bool:
    """Quote occurs on token boundaries and does not cut a number: 99.99, 1,500, -5 or +5 in half."""
    sign = r"(?<![-+\u2212])" if quote[:1].isdigit() else ""
    pattern = rf"(?<!\w)(?<!\d[.,]){sign}{re.escape(quote)}(?!\w)(?![.,]\d)"
    return re.search(pattern, text) is not None


def _check_citations(
    claim: DraftClaim, screening: Screening, corpus: Corpus
) -> tuple[list[str], list[Evidence], list[str], bool]:
    reasons: list[str] = []
    evidence: list[Evidence] = []
    contradictions: list[str] = []
    stale = False
    for cite in claim.citations:
        key = f"{cite.source_id}@{cite.version}"
        rec = screening.find(cite.source_id, cite.version)
        quote = normalise(cite.quote)
        if rec is None:
            reasons.append(f"unknown_source:{key}")
        elif rec.quarantine:
            reasons.append(f"quarantined:{key}:{','.join(rec.quarantine)}")
        elif len(quote) < MIN_QUOTE_CHARS:
            reasons.append(f"quote_too_short:{key}")
        elif not _contains(normalise(rec.source.text), quote):
            reasons.append(f"quote_not_found:{key}")
        elif not _related(claim.text, cite.quote):
            reasons.append(f"quote_unrelated:{key}")
        else:
            evidence.append(Evidence(cite.source_id, cite.version, cite.quote, rec.source.published, corpus.as_of_text))
            stale = stale or rec.stale
            # By topic, not by key: citing a duplicate must still show the conflict its original is part of.
            contradictions += [
                c.contradiction_id for c in screening.contradictions if c.topic == rec.source.topic
            ]
    return reasons, evidence, contradictions, stale


def check_claim(claim: DraftClaim, screening: Screening, corpus: Corpus) -> ClaimCheck:
    """Status 'supported' means: every citation is an approved, unquarantined source version that contains
    the quote, the quote is related to the claim, and every figure in the claim appears in its quotes. It is
    not a judgement that the claim is true: a negated claim, a swapped subject, a changed unit or a
    number written as a word can still pass."""
    if claim.kind == "unknown":
        return ClaimCheck("unknown")
    if claim.kind not in ("claim", "inference"):
        return ClaimCheck("unsupported", (f"bad_kind:{claim.kind}",))
    if claim.kind == "claim" and not claim.citations:
        return ClaimCheck("unsupported", ("no_evidence",))

    # An inference may carry no citations, but every citation it does carry is checked like a claim's.
    reasons, evidence, contradictions, stale = _check_citations(claim, screening, corpus)
    if claim.kind == "claim" and not reasons:  # an inference may derive a figure, so only claims must quote theirs
        quoted = _figures(" ; ".join(c.quote for c in claim.citations))
        reasons += [f"number_not_in_quote:{n}" for n in sorted(_figures(claim.text) - quoted)]
    if reasons:
        return ClaimCheck("unsupported", tuple(reasons))
    status: Status = "supported" if claim.kind == "claim" else "inference"
    return ClaimCheck(status, (), tuple(evidence), tuple(dict.fromkeys(contradictions)), stale)
