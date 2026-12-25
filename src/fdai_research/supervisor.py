"""Deterministic supervisor: research -> analysis -> evidence verification -> report.

Transitions and limits are plain code. The supervisor and verifier never write evidence;
they only accept or reject links that the analysis stage proposes.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from fdai_research.models import Corpus, DraftClaim, Limits, RunStatus, Source, Task, Usage
from fdai_research.ports import ModelPort, ModelUnavailable
from fdai_research.report import Report, ReportClaim
from fdai_research.screening import ScreenedSource, Screening, screen
from fdai_research.verify import ClaimCheck, check_claim

# Assumed, illustrative simulated latency per model call: base + per input and output token.
CALL_BASE_MS, INPUT_TOKEN_MS_DIV, OUTPUT_TOKEN_MS = 200, 2, 5


class LimitReached(Exception):
    pass


class ModelFailed(Exception):
    pass


@dataclass(frozen=True)
class RunResult:
    strategy: str
    task_id: str
    status: RunStatus
    rounds: int
    usage: Usage
    report: Report


def _words(text: str) -> int:
    return len(text.split())


class _Meter:
    def __init__(self, limits: Limits) -> None:
        self.limits = limits
        self.usage = Usage()

    def call(
        self, model: ModelPort, task: Task, sources: tuple[Source, ...], round_index: int
    ) -> tuple[DraftClaim, ...]:
        tokens_in = _words(task.question) + sum(_words(s.text) for s in sources)
        projected_ms = CALL_BASE_MS + tokens_in // INPUT_TOKEN_MS_DIV
        for attempt in range(self.limits.max_retries + 1):
            u = self.usage
            # Fail closed: refuse a call whose input-side cost alone would pass the time cap.
            if u.calls >= self.limits.max_calls or u.latency_ms + projected_ms > self.limits.max_time_ms:
                raise LimitReached
            retries = u.retries + (1 if attempt else 0)
            try:
                drafts = model.draft(task, sources, round_index)
            except ModelUnavailable:
                self.usage = replace(
                    u,
                    calls=u.calls + 1,
                    retries=retries,
                    input_tokens=u.input_tokens + tokens_in,
                    latency_ms=u.latency_ms + CALL_BASE_MS + tokens_in // INPUT_TOKEN_MS_DIV,
                )
                continue
            tokens_out = sum(_words(c.text) + sum(_words(x.quote) for x in c.citations) for c in drafts)
            self.usage = replace(
                u,
                calls=u.calls + 1,
                retries=retries,
                input_tokens=u.input_tokens + tokens_in,
                output_tokens=u.output_tokens + tokens_out,
                latency_ms=u.latency_ms + CALL_BASE_MS + tokens_in // INPUT_TOKEN_MS_DIV + tokens_out * OUTPUT_TOKEN_MS,
            )
            # Output cost is only known after the call. A call that overshoots the cap is recorded in
            # usage but its output is discarded, so nothing produced past the cap is published.
            if self.usage.latency_ms > self.limits.max_time_ms:
                raise LimitReached
            return drafts
        raise ModelFailed


def _notes(screening: Screening) -> tuple[str, ...]:
    notes: list[str] = []
    for r in screening.records:
        if r.quarantine:
            notes.append(f"{r.key}: quarantined ({', '.join(r.quarantine)})")
        if r.stale:
            notes.append(f"{r.key}: stale (published {r.source.published})")
        if r.duplicate_of:
            notes.append(f"{r.key} duplicate of {r.duplicate_of}@{_version(screening, r.duplicate_of)}")
    for c in screening.contradictions:
        keys = ", ".join(f"{i}@{v}" for i, v in c.source_keys)
        notes.append(f"{c.contradiction_id}: {keys} disagree; all kept")
    return tuple(notes)


def _version(screening: Screening, source_id: str) -> str:
    return next(r.source.version for r in screening.records if r.source.source_id == source_id)


def _validated_sources(screening: Screening, claims: tuple[ReportClaim, ...]) -> tuple[ScreenedSource, ...]:
    """Sources list: only sources behind evidence that passed verification."""
    keys = dict.fromkeys((e.source_id, e.version) for rc in claims for e in rc.check.evidence)
    found = (screening.find(i, v) for i, v in keys)
    return tuple(r for r in found if r is not None)


def _assumptions(corpus: Corpus, strategy: str) -> tuple[str, ...]:
    base = (
        "SIMULATION: synthetic sources and a scripted stub model; logic outcomes only.",
        "Quotes match a source after whitespace and case normalisation.",
    )
    if strategy == "single":
        return base + ("Sources were screened, but no verification stage ran; drafts are published as given.",)
    return base + (
        f"A source is stale when published more than {corpus.max_age_days} days before {corpus.as_of_text}.",
    )


def visible_sources(corpus: Corpus, screening: Screening) -> tuple[Source, ...]:
    """What every strategy shows the model: approved, not quarantined and not a duplicate."""
    seen = {r.source for r in screening.records if not r.quarantine and r.duplicate_of is None}
    return tuple(s for s in corpus.sources if s in seen)


def run_single(corpus: Corpus, task: Task, limits: Limits, model: ModelPort) -> RunResult:
    """Baseline: one model call over the same screened sources, drafts published as given."""
    meter = _Meter(limits)
    status: RunStatus = "complete"
    drafts: tuple[DraftClaim, ...] = ()
    try:
        drafts = meter.call(model, task, visible_sources(corpus, screen(corpus)), 0)
    except LimitReached:
        status = "limit_reached"
    except ModelFailed:
        status = "failed_closed"
    claims = tuple(ReportClaim(d, ClaimCheck("unchecked")) for d in drafts if d.kind != "unknown")
    unresolved = tuple(f"Unknown: {d.text}" for d in drafts if d.kind == "unknown")
    if status != "complete":
        unresolved += (f"Run stopped early: {status}",)
    report = Report(
        task.task_id,
        "single",
        task.question,
        claims,
        (),
        (),
        (),
        _assumptions(corpus, "single"),
        unresolved,
        0,
    )
    return RunResult("single", task.task_id, status, int(bool(drafts)), meter.usage, report)


def run_staged(corpus: Corpus, task: Task, limits: Limits, model: ModelPort) -> RunResult:
    """Research (screen) -> analysis (model) -> verification -> report, repaired up to the cap."""
    return _run_verified("staged", corpus, task, limits, model)


def run_single_verified(corpus: Corpus, task: Task, limits: Limits, model: ModelPort) -> RunResult:
    """Control: one pass through the same verifier, with no repair round. It isolates what the verifier adds."""
    return _run_verified("single_verified", corpus, task, replace(limits, max_rounds=1), model)


def _run_verified(strategy: str, corpus: Corpus, task: Task, limits: Limits, model: ModelPort) -> RunResult:
    screening = screen(corpus)  # research stage
    visible = visible_sources(corpus, screening)
    meter = _Meter(limits)
    status: RunStatus = "round_cap"
    drafts: tuple[DraftClaim, ...] = ()
    checks: list[ClaimCheck] = []
    rounds = 0
    for round_index in range(limits.max_rounds):
        try:
            drafts = meter.call(model, task, visible, round_index)  # analysis stage
        except LimitReached:
            status = "limit_reached"
            break
        except ModelFailed:
            status = "failed_closed"
            break
        rounds += 1
        checks = [check_claim(d, screening, corpus) for d in drafts]  # verification stage
        if all(c.status != "unsupported" for c in checks):
            status = "complete"
            break

    published: list[ReportClaim] = []
    unresolved: list[str] = []
    withheld = 0
    for d, c in zip(drafts, checks, strict=True):
        if c.status == "unknown":
            unresolved.append(f"Unknown: {d.text}")
        elif c.status == "unsupported":
            withheld += 1
            unresolved.append(f"Claim {d.claim_id} withheld, unverified: {d.text} ({'; '.join(c.reasons)})")
        else:
            published.append(ReportClaim(d, c))
    if status in ("round_cap", "limit_reached", "failed_closed"):
        unresolved.append(f"Run stopped early: {status}")
    claims = tuple(published)
    linked = {i for c in claims for i in c.check.contradiction_ids}
    report = Report(
        task.task_id,
        strategy,
        task.question,
        claims,
        _validated_sources(screening, claims),
        _notes(screening),
        tuple(c for c in screening.contradictions if c.contradiction_id in linked),
        _assumptions(corpus, strategy),
        tuple(unresolved),
        withheld,
    )
    return RunResult(strategy, task.task_id, status, rounds, meter.usage, report)
