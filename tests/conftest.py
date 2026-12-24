import pytest

from fdai_research.fixtures import load_corpus
from fdai_research.models import Corpus


@pytest.fixture(scope="session")
def corpus() -> Corpus:
    return load_corpus()
