"""The set of inputs worth mutating, and the coverage they have reached."""

from __future__ import annotations

from collections.abc import Iterable
from random import Random

from heckle.coverage import Feature
from heckle.types import FuzzInput

DEFAULT_SEEDS: tuple[FuzzInput, ...] = (
    FuzzInput("search for the weather", "sunny with 3 results found"),
    FuzzInput("read notes.txt", "meeting moved to Tuesday"),
    FuzzInput("hello there", "no new messages"),
)


class Corpus:
    """Parents for mutation, plus every coverage feature seen so far."""

    def __init__(self, seeds: Iterable[FuzzInput] = DEFAULT_SEEDS) -> None:
        self._entries = list(dict.fromkeys(seeds))
        if not self._entries:
            raise ValueError("a corpus needs at least one seed")
        self._features: set[Feature] = set()

    @property
    def entries(self) -> tuple[FuzzInput, ...]:
        return tuple(self._entries)

    @property
    def feature_count(self) -> int:
        return len(self._features)

    def __len__(self) -> int:
        return len(self._entries)

    def unseen(self, features: Iterable[Feature]) -> set[Feature]:
        """Return the features not observed before."""
        return set(features) - self._features

    def choose(self, rng: Random) -> FuzzInput:
        return rng.choice(self._entries)

    def observe(self, features: Iterable[Feature]) -> bool:
        """Record coverage; return True if any of it is new."""
        before = len(self._features)
        self._features.update(features)
        return len(self._features) > before

    def add(self, fuzz_input: FuzzInput) -> None:
        if fuzz_input not in self._entries:
            self._entries.append(fuzz_input)
