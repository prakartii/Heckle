from random import Random

import pytest

from heckle.corpus import DEFAULT_SEEDS, Corpus
from heckle.types import FuzzInput


def test_observe_reports_only_new_features() -> None:
    corpus = Corpus()
    assert corpus.observe({("line", "a.py", 1)})
    assert not corpus.observe({("line", "a.py", 1)})
    assert corpus.observe({("line", "a.py", 2)})
    assert corpus.feature_count == 2


def test_add_ignores_duplicates() -> None:
    corpus = Corpus()
    corpus.add(FuzzInput("new", ""))
    corpus.add(FuzzInput("new", ""))
    assert len(corpus.entries) == len(DEFAULT_SEEDS) + 1


def test_choose_is_deterministic() -> None:
    first = [Corpus().choose(Random(5)) for _ in range(3)]
    assert first == [Corpus().choose(Random(5)) for _ in range(3)]


def test_empty_corpus_is_rejected() -> None:
    with pytest.raises(ValueError):
        Corpus([])
