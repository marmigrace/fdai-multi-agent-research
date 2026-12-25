from dataclasses import replace

import pytest

from fdai_research.models import Corpus, Limits, Task
from fdai_research.stub import StubModel
from fdai_research.supervisor import run_single, run_single_verified, run_staged


def _task(corpus: Corpus, task_id: str) -> Task:
    return next(t for t in corpus.tasks if t.task_id == task_id)


def test_staged_repairs_t1_within_two_rounds(corpus: Corpus) -> None:
    t = _task(corpus, "T1")
    r = run_staged(corpus, t, Limits(), StubModel(t))
    assert r.status == "complete" and r.rounds == 2
    assert [c.status for c in r.report.claims].count("unsupported") == 0
    assert r.report.unresolved == ("Unknown: Alder Queue sustained throughput under production load.",)


def test_iteration_cap_terminates_and_withholds_unsupported(corpus: Corpus) -> None:
    t = _task(corpus, "T3")
    r = run_staged(corpus, t, Limits(max_rounds=3), StubModel(t))
    assert r.status == "round_cap" and r.rounds == 3 and r.usage.calls == 3
    assert [c.claim_id for c in r.report.claims] == ["c2"]
    assert any("withheld" in u and "c1" in u for u in r.report.unresolved)


def test_round_cap_of_one_stops_after_one_call(corpus: Corpus) -> None:
    t = _task(corpus, "T1")
    r = run_staged(corpus, t, Limits(max_rounds=1), StubModel(t))
    assert r.status == "round_cap" and r.usage.calls == 1


def test_transient_failure_is_retried_within_bounds(corpus: Corpus) -> None:
    t = _task(corpus, "T2")
    r = run_staged(corpus, t, Limits(max_retries=1), StubModel(t))
    assert r.status == "complete" and r.usage.calls == 2 and r.usage.retries == 1


def test_retries_exhausted_fails_closed_with_no_claims(corpus: Corpus) -> None:
    t = _task(corpus, "T2")
    r = run_staged(corpus, t, Limits(max_retries=0), StubModel(t))
    assert r.status == "failed_closed" and r.report.claims == ()
    assert r.report.unresolved


def test_call_budget_limits_total_calls(corpus: Corpus) -> None:
    t = _task(corpus, "T1")
    r = run_staged(corpus, t, Limits(max_calls=1), StubModel(t))
    assert r.status == "limit_reached" and r.usage.calls == 1


def test_time_budget_prechecks_projected_cost_and_makes_no_call(corpus: Corpus) -> None:
    t = _task(corpus, "T1")
    r = run_staged(corpus, t, Limits(max_time_ms=1), StubModel(t))
    assert r.status == "limit_reached" and r.usage.calls == 0 and r.report.claims == ()


def test_time_cap_discards_output_of_a_call_that_overshoots(corpus: Corpus) -> None:
    t = _task(corpus, "T1")
    full = run_staged(corpus, t, Limits(max_rounds=1), StubModel(t)).usage.latency_ms
    r = run_staged(corpus, t, Limits(max_rounds=1, max_time_ms=full - 1), StubModel(t))
    assert r.status == "limit_reached" and r.report.claims == ()
    ok = run_staged(corpus, t, Limits(max_rounds=1, max_time_ms=full), StubModel(t))
    assert ok.report.claims


def test_total_time_never_pre_authorises_a_call_beyond_the_cap(corpus: Corpus) -> None:
    t = _task(corpus, "T1")
    one = run_staged(corpus, t, Limits(max_rounds=1), StubModel(t)).usage.latency_ms
    r = run_staged(corpus, t, Limits(max_time_ms=one + 10), StubModel(t))
    assert r.status == "limit_reached" and r.usage.calls == 1


def test_stop_after_round_one_still_publishes_verified_claims_and_withholds_the_rest(corpus: Corpus) -> None:
    t = _task(corpus, "T1")
    r = run_staged(corpus, t, Limits(max_calls=1), StubModel(t))
    assert r.status == "limit_reached" and r.rounds == 1
    assert [c.claim_id for c in r.report.claims] == ["a1", "a2", "a3", "a4"]
    assert r.report.withheld == 4
    assert "Run stopped early: limit_reached" in r.report.unresolved


def test_zero_rounds_is_rejected() -> None:
    with pytest.raises(ValueError):
        Limits(max_rounds=0)


def test_staged_never_shows_quarantined_text_to_model(corpus: Corpus) -> None:
    t = _task(corpus, "T1")
    model = StubModel(t)
    run_staged(corpus, t, Limits(), model)
    assert model.seen_source_ids and not {"S6", "S7"} & set(model.seen_source_ids[0])


def test_every_strategy_shows_the_model_the_same_sources(corpus: Corpus) -> None:
    t = _task(corpus, "T1")
    seen = []
    for run in (run_single, run_single_verified, run_staged):
        model = StubModel(t)
        run(corpus, t, Limits(), model)
        seen += [tuple(ids) for ids in model.seen_source_ids]
    assert set(seen) == {("S1", "S2", "S3", "S4", "S8")}


def test_single_with_verifier_makes_one_pass_and_withholds_what_fails(corpus: Corpus) -> None:
    t = _task(corpus, "T1")
    r = run_single_verified(corpus, t, Limits(), StubModel(t))
    assert r.strategy == r.report.strategy == "single_verified"
    assert r.usage.calls == 1 and r.rounds == 1
    assert [c.claim_id for c in r.report.claims] == ["a1", "a2", "a3", "a4"] and r.report.withheld == 4


def test_single_publishes_drafts_unchecked(corpus: Corpus) -> None:
    t = _task(corpus, "T1")
    r = run_single(corpus, t, Limits(), StubModel(t))
    assert r.usage.calls == 1 and len(r.report.claims) == 8
    assert {c.status for c in r.report.claims} == {"unchecked"}
    assert all(not c.check.contradiction_ids for c in r.report.claims)


def test_both_strategies_obey_same_limits(corpus: Corpus) -> None:
    t = replace(_task(corpus, "T2"), transient_failures=5)
    lim = Limits(max_retries=2, max_calls=3)
    assert run_single(corpus, t, lim, StubModel(t)).usage.calls == 3
    assert run_staged(corpus, t, lim, StubModel(t)).usage.calls == 3
