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


def _text_corpus(corpus: Corpus, text: str) -> Corpus:
    src = next(s for s in corpus.sources if s.source_id == "S1")
    return replace(corpus, sources=(replace(src, text=text),))


@pytest.mark.parametrize(
    ("quote", "claim"),
    [
        ("Alder Queue sustains 800 messages per sec", "Alder Queue sustains 800 messages per sec."),
        ("lder Queue sustains 800 messages per second", "Alder Queue sustains 800 messages per second."),
        ("Alder Queue offers 99.9", "Alder Queue offers 99.9 percent availability."),
        ("Alder Queue offers 99", "Alder Queue offers 99 percent availability."),
        ("5 percent rate of failure", "Alder Queue has a 5 percent rate of failure."),
    ],
)
def test_quote_must_start_and_end_on_token_boundaries(corpus: Corpus, quote: str, claim: str) -> None:
    c = _text_corpus(
        corpus,
        "Alder Queue sustains 800 messages per second. Alder Queue offers 99.99 percent availability. "
        "Cost 2.5 percent rate of failure.",
    )
    c = _check(c, _claim("claim", Citation("S1", "1", quote), text=claim))
    assert c.status == "unsupported" and c.reasons == ("quote_not_found:S1@1",)


def test_whole_token_quote_with_decimal_is_accepted(corpus: Corpus) -> None:
    c = _text_corpus(corpus, "Alder Queue offers 99.99 percent availability.")
    r = _check(
        c,
        _claim(
            "claim",
            Citation("S1", "1", "Alder Queue offers 99.99 percent"),
            text="Alder Queue offers 99.99 percent availability.",
        ),
    )
    assert r.status == "supported"


@pytest.mark.parametrize(
    ("text", "quote"),
    [
        ("Alder Queue sustains 1,500", "Alder Queue sustains 500"),
        ("Alder Queue sustains 1.500", "Alder Queue sustains 500"),
        ("Alder Queue offset is -5 units", "Alder Queue offset is 5 units"),
        ("Alder Queue offset is +5 units", "Alder Queue offset is 5 units"),
        ("the lag stays at 1,500 ms", "stays at 1,5"),
        ("Alder Queue sustains 1,500", "sustains 1"),
    ],
)
def test_numbers_with_separators_and_signs_are_not_cut(corpus: Corpus, text: str, quote: str) -> None:
    src = _text_corpus(corpus, text)
    claim = _claim("claim", Citation("S1", "1", quote), text=quote)
    assert _check(src, claim).status == "unsupported"


def test_number_quote_matches_whole_number_with_separator(corpus: Corpus) -> None:
    src = _text_corpus(corpus, "Alder Queue sustains 1,500 messages")
    claim = _claim("claim", Citation("S1", "1", "Alder Queue sustains 1,500"), text="Alder Queue sustains 1,500")
    assert _check(src, claim).status == "supported"


@pytest.mark.parametrize(
    ("text", "missing"),
    [
        ("Birch Queue sustains 900 messages per second.", "900"),
        ("Birch Queue sustains 4,500 messages per second.", "4500"),
        ("Birch Queue sustains -450 messages per second.", "-450"),
        ("Birch Queue sustains 450 messages per second for 99.9 percent of the day.", "99.9"),
    ],
)
def test_a_figure_that_is_not_in_the_quote_fails_the_claim(corpus: Corpus, text: str, missing: str) -> None:
    cite = Citation("S2", "2", "Birch Queue sustains 450 messages per second")
    c = _check(corpus, _claim("claim", cite, text=text))
    assert c.status == "unsupported" and c.reasons == (f"number_not_in_quote:{missing}",) and c.evidence == ()


@pytest.mark.parametrize(
    ("figure", "quoted"),
    [(".5", "5"), ("v9", "v2"), ("x900", "800"), ("800K", "800"), ("8e5", "8"), ("50%", "50"), ("15,00", "1,500")],
)
def test_a_figure_must_match_as_a_whole(corpus: Corpus, figure: str, quoted: str) -> None:
    src = _text_corpus(corpus, f"Alder Queue sustains {quoted} messages")
    cite = Citation("S1", "1", f"Alder Queue sustains {quoted} messages")
    c = _check(src, _claim("claim", cite, text=f"Alder Queue sustains {figure} messages"))
    assert c.status == "unsupported" and c.reasons[0].startswith("number_not_in_quote:")


def test_a_thousands_separator_does_not_change_a_figure(corpus: Corpus) -> None:
    src = _text_corpus(corpus, "Alder Queue sustains 1,500 messages")
    cite = Citation("S1", "1", "Alder Queue sustains 1,500 messages")
    assert _check(src, _claim("claim", cite, text="Alder Queue sustains 1500 messages.")).status == "supported"


def test_figures_may_be_spread_over_several_quotes(corpus: Corpus) -> None:
    cites = (Citation("S2", "2", "sustains 450 messages per second"), Citation("S3", "1", "300 messages per second"))
    c = _check(corpus, _claim("claim", *cites, text="Queues sustain 300 to 450 messages per second."))
    assert c.status == "supported"


def test_an_inference_may_derive_a_figure(corpus: Corpus) -> None:
    cite = Citation("S2", "2", "Birch Queue sustains 450 messages per second")
    c = _check(corpus, _claim("inference", cite, text="Birch Queue probably misses 500 messages per second."))
    assert c.status == "inference"


def test_known_limit_a_negated_claim_still_passes(corpus: Corpus) -> None:
    """Documents a gap the comparison states: the check finds the quote, it does not read the claim."""
    cite = Citation("S2", "2", "sustains 450 messages per second")
    text = "Birch Queue never sustains 450 messages per second."
    assert _check(corpus, _claim("claim", cite, text=text)).status == "supported"


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("source_id", ["S1", "S5"])
def test_citing_a_duplicate_still_shows_the_contradiction(corpus: Corpus, source_id: str, reverse: bool) -> None:
    c = replace(corpus, sources=corpus.sources[::-1]) if reverse else corpus
    cite = Citation(source_id, "1", "sustains 800 messages per second")
    r = _check(c, _claim("claim", cite, text="Alder Queue sustains 800 messages per second."))
    assert r.status == "supported" and r.contradiction_ids == ("contradiction:alder.throughput",)
