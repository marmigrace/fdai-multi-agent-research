"""Run three strategies on the same tasks, screened sources, stub and limits, then re-check every output.

The re-check uses the same rule as the verifier, so a verified strategy always scores 0 unsupported.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from fdai_research.fixtures import load_corpus
from fdai_research.models import Corpus, Limits
from fdai_research.screening import screen
from fdai_research.stub import StubModel
from fdai_research.supervisor import RunResult, run_single, run_single_verified, run_staged
from fdai_research.verify import check_claim

RESULTS_PATH = Path(__file__).resolve().parents[2] / "docs" / "evals" / "single-vs-staged.md"


@dataclass(frozen=True)
class Metrics:
    strategy: str
    tasks: int
    published: int
    supported: int
    inference: int
    uncited_inference: int
    unsupported: int
    withheld: int
    stale: int
    contested: int
    contested_flagged: int | None  # None: the strategy has no stage that looks for contradictions
    calls: int
    retries: int
    input_tokens: int
    output_tokens: int
    latency_ms: int
    cost_micro_usd: int
    statuses: str

    @property
    def coverage(self) -> str:
        material = self.supported + self.unsupported
        return f"{self.supported}/{material} ({self.supported / material:.0%})" if material else "n/a, none published"

    @property
    def unsupported_shown(self) -> str:
        """An empty report is not a clean one, so it does not score 0."""
        return str(self.unsupported) if self.published else "n/a, none published"


def _metrics(strategy: str, results: list[RunResult], corpus: Corpus) -> Metrics:
    screening = screen(corpus)
    pairs = [(c, check_claim(c.draft, screening, corpus)) for r in results for c in r.report.claims]
    judged = [check.status for _, check in pairs]
    # Contested is judged the same way for every strategy; flagged is what the strategy's own report said.
    contested = [c for c, check in pairs if check.contradiction_ids]
    return Metrics(
        strategy=strategy,
        tasks=len(results),
        published=len(judged),
        supported=judged.count("supported"),
        inference=judged.count("inference"),
        uncited_inference=sum(check.status == "inference" and not check.evidence for _, check in pairs),
        unsupported=judged.count("unsupported"),
        withheld=sum(r.report.withheld for r in results),
        stale=sum(check.stale for _, check in pairs),
        contested=len(contested),
        contested_flagged=None if strategy == "single" else sum(bool(c.check.contradiction_ids) for c in contested),
        calls=sum(r.usage.calls for r in results),
        retries=sum(r.usage.retries for r in results),
        input_tokens=sum(r.usage.input_tokens for r in results),
        output_tokens=sum(r.usage.output_tokens for r in results),
        latency_ms=sum(r.usage.latency_ms for r in results),
        cost_micro_usd=sum(r.usage.cost_micro_usd for r in results),
        statuses=", ".join(f"{r.task_id}={r.status}" for r in results),
    )


def run_comparison(corpus: Corpus, limits: Limits) -> tuple[Metrics, Metrics, Metrics]:
    runners = {"single": run_single, "single_verified": run_single_verified, "staged": run_staged}
    out = []
    for name, run in runners.items():
        results = [run(corpus, t, limits, StubModel(t)) for t in corpus.tasks]
        out.append(_metrics(name, results, corpus))
    return out[0], out[1], out[2]


def render_results(metrics: tuple[Metrics, Metrics, Metrics], limits: Limits) -> str:
    rows: list[tuple[str, Callable[[Metrics], object]]] = [
        ("Published claims", lambda m: m.published),
        ("Quote found and related, figures match", lambda m: m.supported),
        ("Labelled inference (with no citation)", lambda m: f"{m.inference} ({m.uncited_inference})"),
        ("Unsupported published claims", lambda m: m.unsupported_shown),
        ("Evidence coverage (quote found / claims, without inferences)", lambda m: m.coverage),
        ("Claims withheld as unverified", lambda m: m.withheld),
        ("Published claims resting on a stale source", lambda m: m.stale),
        ("Published claims on a contested topic", lambda m: m.contested),
        (
            "Contested claims the report flags",
            lambda m: "not run" if m.contested_flagged is None else m.contested_flagged,
        ),
        ("Model calls (retries)", lambda m: f"{m.calls} ({m.retries})"),
        ("Tokens in / out (word count)", lambda m: f"{m.input_tokens} / {m.output_tokens}"),
        ("Latency, simulated (ms)", lambda m: m.latency_ms),
        ("Cost, assumed (micro-USD)", lambda m: m.cost_micro_usd),
        ("Run status per task", lambda m: m.statuses),
    ]
    s = metrics[0]
    lines = [
        "# Single pass vs staged supervisor: SIMULATION",
        "",
        "SIMULATION: synthetic sources, a scripted stub model, logic outcomes only. "
        "Generated by `make compare`; do not edit by hand.",
        "",
        f"Same tasks ({s.tasks}), screened sources (fixtures/synthetic_research.json), stub and limits: "
        f"rounds {limits.max_rounds}, calls {limits.max_calls}, retries {limits.max_retries}, "
        f"time {limits.max_time_ms} ms simulated.",
        "",
        "- **Single pass:** one model call, drafts published as given.",
        "- **Single pass + verifier:** the same call, then the same verifier. No repair round.",
        "- **Staged supervisor:** the verifier, then a second round to repair what failed.",
        "",
        "| Metric | Single pass | Single pass + verifier | Staged supervisor |",
        "|---|---|---|---|",
    ]
    lines += ["| " + " | ".join([name, *(str(f(m)) for m in metrics)]) + " |" for name, f in rows]
    lines += [
        "",
        "## Cost assumptions",
        "",
        "- Tokens are whitespace word counts, not a real tokenizer.",
        "- 1 micro-USD per input token and 3 per output token. Illustrative, not a provider price.",
        "- Latency per call is 200 ms plus half a millisecond per input token and 5 ms per "
        "output token. Assumed, not measured; no wall clock is used.",
        "",
        "## Limitations",
        "",
        "- A found quote is not a true claim. The check wants an approved source, a quote that is really "
        "there and shares enough words with the claim, and every figure in the claim written the same way in "
        "its quotes. It misses negation, a swapped subject, a changed unit, a figure written as a word, and "
        "figures quoted for the wrong thing. Inferences skip the figure check, because they may derive one.",
        "- The table uses the verifier's own rule, so 0 unsupported claims is guaranteed for both verified "
        "columns. It shows the rule was applied, not that the rule is right.",
        "- The verifier explains the drop in unsupported claims. A single pass with the verifier gets there "
        "without the supervisor.",
        "- The second round's drafts are scripted to repair the first, so the staged column's extra claims "
        "are an input to the simulation, not a result. It says nothing about real model quality.",
        "- An inference with no citation is published with its label and left out of evidence coverage.",
        "- `round_cap` means drafts still failed the check when the rounds ran out. The single pass with the "
        "verifier is allowed one round.",
        "- The stub cites two sources that screening removed, as a model that invents a citation would.",
        "- Only the analysis role calls the model. Research, verification and report are "
        "deterministic code, so this is a staged pipeline, not proof that several LLM agents help.",
        "- Three small tasks, one source set, no human preference score, no repeated trials.",
        "- Not shown: any gain from multi-agent orchestration on real models.",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    limits = Limits()
    text = render_results(run_comparison(load_corpus(), limits), limits)
    if "--write" in argv:
        RESULTS_PATH.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
