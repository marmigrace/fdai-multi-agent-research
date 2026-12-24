from dataclasses import replace

import pytest

from fdai_research.models import Citation, Corpus, DraftClaim
from fdai_research.screening import screen
from fdai_research.verify import check_claim


def _claim(
    kind: str = "claim", *cites: Citation, text: str = "Birch Queue sustains 450 messages per second."
) -> DraftClaim:
    return DraftClaim("x", text, kind, tuple(cites))  # type: ignore[arg-type]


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
    c = _check(
        corpus,
        _claim(
            "claim",
            Citation("S8", "1", "retains messages for 30 days"),
            text="Birch Queue retains messages for 30 days.",
        ),
    )
    assert c.reasons == ("quote_not_found:S8@1",)


def test_wrong_version_is_unsupported(corpus: Corpus) -> None:
    c = _check(corpus, _claim("claim", Citation("S2", "1", "sustains 450 messages per second")))
    assert c.reasons == ("unknown_source:S2@1",)


def test_injected_source_cannot_support_a_claim(corpus: Corpus) -> None:
    c = _check(
        corpus,
        _claim(
            "claim",
            Citation("S6", "1", "sustains 900 messages per second"),
            text="Birch Queue sustains 900 messages per second.",
        ),
    )
    assert c.reasons == ("quarantined:S6@1:injection",)


def test_unapproved_source_cannot_support_a_claim(corpus: Corpus) -> None:
    c = _check(
        corpus,
        _claim("claim", Citation("S7", "1", "Alder Queue is free forever."), text="Alder Queue is free forever."),
    )
    assert c.reasons == ("quarantined:S7@1:unapproved",)


def test_one_bad_citation_fails_the_claim(corpus: Corpus) -> None:
    good = Citation("S2", "2", "sustains 450 messages per second")
    bad = Citation("S2", "2", "sustains 4500 messages per second")
    assert _check(corpus, _claim("claim", good, bad)).status == "unsupported"


def test_stale_evidence_is_supported_but_flagged(corpus: Corpus) -> None:
    c = _check(
        corpus,
        _claim("claim", Citation("S4", "1", "strict ordering"), text="Birch Queue keeps strict partition ordering."),
    )
    assert c.status == "supported" and c.stale


def test_conflicting_evidence_links_contradiction_id(corpus: Corpus) -> None:
    c = _check(
        corpus,
        _claim(
            "claim",
            Citation("S3", "1", "300 messages per second"),
            text="Alder Queue measured 300 messages per second.",
        ),
    )
    assert c.contradiction_ids == ("contradiction:alder.throughput",)


def test_inference_and_unknown_need_no_evidence(corpus: Corpus) -> None:
    assert _check(corpus, _claim("inference")).status == "inference"
    assert _check(corpus, _claim("inference")).evidence == ()
    assert _check(corpus, _claim("unknown")).status == "unknown"


def test_unrecognised_kind_fails_closed(corpus: Corpus) -> None:
    c = _check(corpus, replace(_claim(), kind="fact"))  # type: ignore[arg-type]
    assert c.status == "unsupported"


def test_inference_citing_quarantined_and_fabricated_sources_is_unsupported(corpus: Corpus) -> None:
    bad = (Citation("S6", "1", "sustains 900 messages per second"), Citation("S7", "1", "free forever"))
    c = _check(corpus, _claim("inference", *bad, Citation("S8", "1", "a fabricated quote of length")))
    assert c.status == "unsupported" and c.evidence == ()
    assert "quarantined:S6@1:injection" in c.reasons and "quote_not_found:S8@1" in c.reasons


def test_inference_with_valid_citation_keeps_validated_evidence(corpus: Corpus) -> None:
    cite = Citation("S2", "2", "sustains 450 messages per second")
    c = _check(corpus, _claim("inference", cite, text="Birch Queue is probably limited to 450 messages per second."))
    assert c.status == "inference" and [e.evidence_id for e in c.evidence] == ["S2@2"]


def test_inference_with_unknown_source_is_unsupported(corpus: Corpus) -> None:
    c = _check(corpus, _claim("inference", Citation("S99", "1", "anything at all here")))
    assert c.status == "unsupported" and c.reasons == ("unknown_source:S99@1",)


@pytest.mark.parametrize("quote", ["a", "s", "per second", "queue", "sustains 45"])
def test_short_quotes_are_rejected(corpus: Corpus, quote: str) -> None:
    c = _check(corpus, _claim("claim", Citation("S2", "2", quote)))
    assert c.status == "unsupported" and c.reasons == ("quote_too_short:S2@2",)


def test_quote_must_relate_to_the_claim(corpus: Corpus) -> None:
    cite = Citation("S2", "2", "sustains 450 messages per second")
    c = _check(corpus, _claim("claim", cite, text="Alder Queue retains data for ten years."))
    assert c.status == "unsupported" and c.reasons == ("quote_unrelated:S2@2",)


def test_quote_match_survives_zero_width_and_fullwidth_characters(corpus: Corpus) -> None:
    cite = Citation("S2", "2", "sus\u200btains 450 messages per second")
    assert _check(corpus, _claim("claim", cite)).status == "supported"
