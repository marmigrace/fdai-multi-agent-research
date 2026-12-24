from fdai_research.models import Corpus, Limits
from fdai_research.report import render
from fdai_research.stub import StubModel
from fdai_research.supervisor import run_staged


def test_report_lists_sources_assumptions_unresolved_and_flags(corpus: Corpus) -> None:
    t = corpus.tasks[0]
    text = render(run_staged(corpus, t, Limits(), StubModel(t)).report)
    for heading in ("## Claims", "## Sources", "## Source screening", "## Assumptions", "## Unresolved questions"):
        assert heading in text
    assert "[inference]" in text and "contradiction:alder.throughput" in text
    assert "stale" in text and "S5@1 duplicate of S1@1" in text
    assert "S6@1: quarantined (injection)" in text
    assert "S7@1: quarantined (unapproved)" in text


def test_cited_sources_exclude_quarantined_ones(corpus: Corpus) -> None:
    t = corpus.tasks[0]
    rep = run_staged(corpus, t, Limits(), StubModel(t)).report
    assert {s.key for s in rep.sources}.isdisjoint({"S6@1", "S7@1"})
