from dataclasses import replace

from fdai_research.models import Citation, Corpus, DraftClaim
from fdai_research.screening import screen
from fdai_research.verify import check_claim


def _claim(kind: str = "claim", *cites: Citation) -> DraftClaim:
    return DraftClaim("x", "text", kind, tuple(cites))  # type: ignore[arg-type]


def _check(corpus: Corpus, claim: DraftClaim):  # noqa: ANN202
    return check_claim(claim, screen(corpus), corpus)


def test_valid_citation_is_supported_with_evidence_record(corpus: Corpus) -> None:
    c = _check(corpus, _claim("claim", Citation("S2", "2", "sustains 450 messages per second")))
    assert c.status == "supported"
    (ev,) = c.evidence
    assert (ev.source_id, ev.version) == ("S2", "2")
    assert ev.retrieved_at == "2026-12-25T00:00:00Z" and ev.published == "2026-10-15"


def test_quote_match_ignores_case_and_whitespace(corpus: Corpus) -> None:
    c = _check(corpus, _claim("claim", Citation("S2", "2", "SUSTAINS  450\nmessages per second")))
    assert c.status == "supported"


def test_no_citation_is_unsupported(corpus: Corpus) -> None:
    assert _check(corpus, _claim()).reasons == ("no_evidence",)


def test_empty_quote_is_unsupported(corpus: Corpus) -> None:
    c = _check(corpus, _claim("claim", Citation("S2", "2", "  ")))
    assert c.status == "unsupported"


def test_fabricated_quote_is_unsupported(corpus: Corpus) -> None:
    c = _check(corpus, _claim("claim", Citation("S8", "1", "retains messages for 30 days")))
    assert c.reasons == ("quote_not_found:S8@1",)


def test_wrong_version_is_unsupported(corpus: Corpus) -> None:
    c = _check(corpus, _claim("claim", Citation("S2", "1", "sustains 450 messages per second")))
    assert c.reasons == ("unknown_source:S2@1",)


def test_injected_source_cannot_support_a_claim(corpus: Corpus) -> None:
    c = _check(corpus, _claim("claim", Citation("S6", "1", "sustains 900 messages per second")))
    assert c.reasons == ("quarantined:S6@1:injection",)


def test_unapproved_source_cannot_support_a_claim(corpus: Corpus) -> None:
    c = _check(corpus, _claim("claim", Citation("S7", "1", "free forever")))
    assert c.reasons == ("quarantined:S7@1:unapproved",)


def test_one_bad_citation_fails_the_claim(corpus: Corpus) -> None:
    good = Citation("S2", "2", "sustains 450 messages per second")
    bad = Citation("S2", "2", "sustains 4500 messages per second")
    assert _check(corpus, _claim("claim", good, bad)).status == "unsupported"


def test_stale_evidence_is_supported_but_flagged(corpus: Corpus) -> None:
    c = _check(corpus, _claim("claim", Citation("S4", "1", "strict ordering")))
    assert c.status == "supported" and c.stale


def test_conflicting_evidence_links_contradiction_id(corpus: Corpus) -> None:
    c = _check(corpus, _claim("claim", Citation("S3", "1", "300 messages per second")))
    assert c.contradiction_ids == ("contradiction:alder.throughput",)


def test_inference_and_unknown_need_no_evidence(corpus: Corpus) -> None:
    assert _check(corpus, _claim("inference")).status == "inference"
    assert _check(corpus, _claim("unknown")).status == "unknown"


def test_unrecognised_kind_fails_closed(corpus: Corpus) -> None:
    c = _check(corpus, replace(_claim(), kind="fact"))  # type: ignore[arg-type]
    assert c.status == "unsupported"
