"""Load the synthetic corpus into frozen dataclasses."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, cast

from fdai_research.models import Citation, Corpus, DraftClaim, Source, Task

FIXTURE_PATH = Path(__file__).resolve().parents[2] / "fixtures" / "synthetic_research.json"


def _claim(raw: dict[str, Any]) -> DraftClaim:
    cites = tuple(Citation(**c) for c in raw["citations"])
    return DraftClaim(raw["claim_id"], raw["text"], raw["kind"], cites)


def load_corpus(path: Path = FIXTURE_PATH) -> Corpus:
    raw = cast("dict[str, Any]", json.loads(path.read_text(encoding="utf-8")))
    tasks = tuple(
        Task(
            t["task_id"],
            t["question"],
            t["transient_failures"],
            tuple(tuple(_claim(c) for c in rnd) for rnd in t["drafts"]),
        )
        for t in raw["tasks"]
    )
    return Corpus(
        as_of=datetime.fromisoformat(raw["as_of"]),
        as_of_text=raw["as_of"],
        max_age_days=raw["max_age_days"],
        approved=frozenset(raw["approved_source_ids"]),
        sources=tuple(Source(**s) for s in raw["sources"]),
        tasks=tasks,
    )
