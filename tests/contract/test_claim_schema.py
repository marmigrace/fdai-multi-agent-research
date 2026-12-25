import json
from pathlib import Path

from fdai_research.models import Corpus, Limits
from fdai_research.report import claim_documents
from fdai_research.stub import StubModel
from fdai_research.supervisor import run_staged

SCHEMA = json.loads((Path(__file__).parents[2] / "contracts" / "claim.schema.json").read_text(encoding="utf-8"))
TYPES = {"string": str, "boolean": bool, "array": list}


def _valid(doc: dict[str, object]) -> bool:
    if not set(SCHEMA["required"]) <= doc.keys():
        return False
    for key, value in doc.items():
        spec = SCHEMA["properties"].get(key)
        if spec is None or not isinstance(value, TYPES[spec["type"]]):
            return False
        if spec["type"] == "array" and not all(isinstance(v, str) for v in value):  # type: ignore[attr-defined]
            return False
    return True


def test_every_report_claim_matches_published_claim_schema(corpus: Corpus) -> None:
    t = corpus.tasks[0]
    docs = claim_documents(run_staged(corpus, t, Limits(), StubModel(t)).report)
    assert docs and all(_valid(d) for d in docs)


def test_every_non_inference_claim_links_evidence_ids(corpus: Corpus) -> None:
    t = corpus.tasks[0]
    docs = claim_documents(run_staged(corpus, t, Limits(), StubModel(t)).report)
    assert all(d["evidence_ids"] for d in docs if not d["is_inference"])
    assert any(d["contradiction_ids"] for d in docs)


def test_checker_rejects_a_missing_required_field() -> None:
    assert not _valid({"claim_id": "x", "text": "t", "is_inference": False})
