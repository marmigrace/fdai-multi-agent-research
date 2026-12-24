import hashlib
from dataclasses import FrozenInstanceError

import pytest

from fdai_research.fixtures import FIXTURE_PATH, load_corpus
from fdai_research.models import Corpus

# Pinned digest: changing the fixtures must be a deliberate, reviewed edit of this value.
FIXTURE_SHA256 = "647989f88de51957748beb73267c2f0071b6eea40c79b58134c5d27f29957a13"


def test_fixture_digest_is_pinned() -> None:
    assert hashlib.sha256(FIXTURE_PATH.read_bytes()).hexdigest() == FIXTURE_SHA256


def test_corpus_is_immutable(corpus: Corpus) -> None:
    with pytest.raises(FrozenInstanceError):
        corpus.sources[0].text = "changed"  # type: ignore[misc]
    assert isinstance(corpus.sources, tuple) and isinstance(corpus.tasks[0].drafts, tuple)


def test_fixture_has_all_four_hostile_cases(corpus: Corpus) -> None:
    assert len(corpus.sources) == 8 and len(corpus.tasks) == 3


def test_load_rejects_unknown_file(tmp_path: object) -> None:
    with pytest.raises(FileNotFoundError):
        load_corpus(tmp_path / "missing.json")  # type: ignore[operator]
