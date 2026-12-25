from pathlib import Path

from fdai_research.compare import RESULTS_PATH, render_results, run_comparison
from fdai_research.models import Corpus, Limits


def test_comparison_is_deterministic(corpus: Corpus) -> None:
    assert run_comparison(corpus, Limits()) == run_comparison(corpus, Limits())


def test_committed_results_match_a_fresh_run(corpus: Corpus) -> None:
    fresh = render_results(run_comparison(corpus, Limits()), Limits())
    assert Path(RESULTS_PATH).read_text(encoding="utf-8") == fresh


def test_expected_metrics_on_fixed_tasks(corpus: Corpus) -> None:
    single, verified, staged = run_comparison(corpus, Limits())
    assert (single.strategy, verified.strategy, staged.strategy) == ("single", "single_verified", "staged")
    assert (single.published, single.unsupported, single.supported) == (11, 5, 6)
    assert (staged.published, staged.supported, staged.inference) == (8, 7, 1)
    assert staged.unsupported == 0 and staged.withheld == 1
    assert (verified.published, verified.supported, verified.unsupported, verified.withheld) == (6, 6, 0, 5)
    assert staged.uncited_inference == 1
    assert staged.calls > single.calls == verified.calls


def test_every_strategy_is_judged_on_contested_and_stale_claims(corpus: Corpus) -> None:
    single, verified, staged = run_comparison(corpus, Limits())
    assert (single.contested, verified.contested, staged.contested) == (3, 3, 3)
    assert (single.stale, verified.stale, staged.stale) == (1, 1, 1)
    assert single.contested_flagged is None  # no contradiction stage ran, which is not the same as finding none
    assert (verified.contested_flagged, staged.contested_flagged) == (3, 3)


def test_an_empty_report_does_not_score_as_a_clean_one(corpus: Corpus) -> None:
    limits = Limits(max_time_ms=1)
    metrics = run_comparison(corpus, limits)
    assert all(m.published == 0 for m in metrics)
    assert all(m.unsupported_shown == m.coverage == "n/a, none published" for m in metrics)
    assert "n/a, none published" in render_results(metrics, limits)


def test_results_are_labelled_simulation_with_limitations(corpus: Corpus) -> None:
    text = render_results(run_comparison(corpus, Limits()), Limits())
    assert "SIMULATION" in text and "Limitations" in text and "Cost assumptions" in text
