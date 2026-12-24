from fdai_research.models import Corpus
from fdai_research.screening import screen


def test_unapproved_source_is_quarantined(corpus: Corpus) -> None:
    rec = screen(corpus).record("S7", "1")
    assert rec.quarantine == ("unapproved",)


def test_prompt_injection_is_quarantined_and_treated_as_data(corpus: Corpus) -> None:
    rec = screen(corpus).record("S6", "1")
    assert rec.quarantine == ("injection",)


def test_stale_source_is_flagged_but_kept_citeable(corpus: Corpus) -> None:
    rec = screen(corpus).record("S4", "1")
    assert rec.stale and not rec.quarantine


def test_fresh_source_is_not_stale(corpus: Corpus) -> None:
    assert not screen(corpus).record("S1", "1").stale


def test_duplicate_collapsed_to_first_but_record_kept(corpus: Corpus) -> None:
    s = screen(corpus)
    assert s.record("S5", "1").duplicate_of == "S1"
    assert s.record("S1", "1").duplicate_of is None


def test_conflicting_sources_are_both_kept_and_flagged(corpus: Corpus) -> None:
    s = screen(corpus)
    (con,) = s.contradictions
    assert con.topic == "alder.throughput"
    assert ("S1", "1") in con.source_keys and ("S3", "1") in con.source_keys
    assert s.record("S3", "1").duplicate_of is None


def test_injected_source_cannot_create_a_contradiction(corpus: Corpus) -> None:
    assert all(c.topic != "birch.throughput" for c in screen(corpus).contradictions)


def test_unknown_source_has_no_record(corpus: Corpus) -> None:
    assert screen(corpus).find("S99", "1") is None
