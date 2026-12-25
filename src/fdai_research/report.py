"""Report model and rendering: sources, assumptions and unresolved questions are always present."""

from __future__ import annotations

from dataclasses import dataclass

from fdai_research.models import DraftClaim, Status
from fdai_research.screening import Contradiction, ScreenedSource
from fdai_research.textnorm import one_line
from fdai_research.verify import ClaimCheck

# What a reader sees. "supported" means a matching quote was found, so the report says that and no more.
LABELS: dict[Status, str] = {"supported": "quote found"}


@dataclass(frozen=True)
class ReportClaim:
    draft: DraftClaim
    check: ClaimCheck

    @property
    def claim_id(self) -> str:
        return self.draft.claim_id

    @property
    def status(self) -> Status:
        return self.check.status


@dataclass(frozen=True)
class Report:
    task_id: str
    strategy: str
    question: str
    claims: tuple[ReportClaim, ...]
    sources: tuple[ScreenedSource, ...]
    screening_notes: tuple[str, ...]
    contradictions: tuple[Contradiction, ...]
    assumptions: tuple[str, ...]
    unresolved: tuple[str, ...]
    withheld: int


def claim_documents(report: Report) -> list[dict[str, object]]:
    """Claims shaped as contracts/claim.schema.json."""
    return [
        {
            "claim_id": c.claim_id,
            "text": c.draft.text,
            "evidence_ids": [e.evidence_id for e in c.check.evidence],
            "is_inference": c.status == "inference",
            "contradiction_ids": list(c.check.contradiction_ids),
        }
        for c in report.claims
    ]


def render(report: Report) -> str:
    """Every untrusted string goes through one_line, so it cannot add lines, headings or control codes."""
    o = one_line
    out = [f"# {o(report.task_id)} ({o(report.strategy)})", "", f"Question: {o(report.question)}", "", "## Claims", ""]
    for c in report.claims:
        label = f"[{LABELS.get(c.status, c.status)}]"
        flags = ("[stale] " if c.check.stale else "") + " ".join(c.check.contradiction_ids)
        ev = "; ".join(
            f'{e.evidence_id} "{e.quote}" (published {e.published}, retrieved {e.retrieved_at})'
            for e in c.check.evidence
        )
        out.append(o(f"- {c.claim_id} {label} {c.draft.text} {flags}"))
        if ev:
            out.append("  " + o(f"- evidence: {ev}"))
    out += ["", "## Sources", ""]
    out += [o(f"- {s.key}: {s.source.title}") for s in report.sources] or [
        "- none (no verification stage ran; citations not validated)" if report.strategy == "single" else "- none"
    ]
    out += ["", "## Source screening", ""]
    out += [o(f"- {n}") for n in report.screening_notes] or ["- not performed"]
    out += ["", "## Assumptions", ""] + [o(f"- {a}") for a in report.assumptions]
    out += ["", "## Unresolved questions", ""]
    out += [o(f"- {u}") for u in report.unresolved] or ["- none"]
    return "\n".join(out) + "\n"
