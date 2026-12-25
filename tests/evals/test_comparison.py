from pathlib import Path

from fdai_research.compare import RESULTS_PATH, render_results, run_comparison
from fdai_research.models import Corpus, Limits


def test_comparison_is_deterministic(corpus: Corpus) -> None:
    assert run_comparison(corpus, Limits()) == run_comparison(corpus, Limits())


def test_committed_results_match_a_fresh_run(corpus: Corpus) -> None:
    fresh = render_results(run_comparison(corpus, Limits()), Limits())
    assert Path(RESULTS_PATH).read_text(encoding="utf-8") == fresh


def test_expected_metrics_on_fixed_tasks(corpus: Corpus) -> None:
    single, staged = run_comparison(corpus, Limits())
    assert (single.strategy, staged.strategy) == ("single", "staged")
    assert (single.published, single.unsupported, single.supported) == (11, 5, 6)
    assert (staged.published, staged.supported, staged.inference) == (8, 7, 1)
    assert staged.unsupported == 0 and staged.withheld == 1
    assert single.contradictions_surfaced == 0 and staged.contradictions_surfaced == 2
    assert staged.calls > single.calls


def test_results_are_labelled_simulation_with_limitations(corpus: Corpus) -> None:
    text = render_results(run_comparison(corpus, Limits()), Limits())
    assert "SIMULATION" in text and "Limitations" in text and "Cost assumptions" in text
