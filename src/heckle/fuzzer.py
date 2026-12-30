"""The fuzzing loop, in random and coverage-guided modes."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, replace
from random import Random
from typing import Literal

from heckle.corpus import DEFAULT_SEEDS, Corpus
from heckle.coverage import Feature, LineTracer, source_file_of, tool_edges
from heckle.executor import Agent, execute
from heckle.mutators import DEFAULT_DICTIONARY, mutate
from heckle.oracles import Signature, Violation, check
from heckle.toolbox import DEFAULT_MAX_STEPS
from heckle.types import FuzzInput, Trace

Mode = Literal["random", "guided"]


@dataclass(frozen=True)
class Bug:
    """The first execution that produced a signature, and how often it recurred."""

    violation: Violation
    first_found: int
    fuzz_input: FuzzInput
    trace: Trace
    hits: int = 1

    @property
    def signature(self) -> Signature:
        return self.violation.signature


@dataclass(frozen=True)
class Execution:
    """What one execution did, as reported to an observer."""

    index: int
    fuzz_input: FuzzInput
    trace: Trace
    new_features: frozenset[Feature]
    coverage: int
    kept: bool
    corpus_size: int
    new_bugs: tuple[Bug, ...]
    bug_count: int


Observer = Callable[[Execution], None]


@dataclass(frozen=True)
class FuzzResult:
    mode: Mode
    seed: int
    executions: int
    bugs: tuple[Bug, ...]
    corpus: tuple[FuzzInput, ...]
    coverage: int

    @property
    def corpus_size(self) -> int:
        return len(self.corpus)


def run_once(
    agent: Agent, fuzz_input: FuzzInput, tracer: LineTracer, max_steps: int
) -> tuple[Trace, set[Feature]]:
    """Execute one input and return its trace and coverage."""
    with tracer.measure() as features:
        trace = execute(agent, fuzz_input, max_steps=max_steps)
    features.update(tool_edges(trace.calls))
    return trace, features


def fuzz(
    agent: Agent,
    *,
    execs: int,
    seed: int,
    mode: Mode = "guided",
    seeds: Iterable[FuzzInput] = DEFAULT_SEEDS,
    dictionary: Sequence[str] = DEFAULT_DICTIONARY,
    targets: Iterable[str] | None = None,
    max_steps: int = DEFAULT_MAX_STEPS,
    observer: Observer | None = None,
) -> FuzzResult:
    """Fuzz ``agent`` for ``execs`` executions.

    In ``random`` mode every parent is a seed. In ``guided`` mode inputs that
    add coverage join the corpus and can be mutated further.

    ``observer`` is told about every execution. It cannot influence the run,
    but an exception it raises stops it.
    """
    if mode not in ("random", "guided"):
        raise ValueError(f"unknown mode: {mode!r}")
    rng = Random(seed)
    corpus = Corpus(seeds)
    initial = corpus.entries
    tracer = LineTracer(targets or [source_file_of(agent)])
    bugs: dict[Signature, Bug] = {}

    for index in range(1, execs + 1):
        if index <= len(initial):
            candidate = initial[index - 1]
        else:
            pool = corpus.entries if mode == "guided" else initial
            candidate = mutate(rng.choice(pool), rng, rng.choice(pool), dictionary)
        trace, features = run_once(agent, candidate, tracer, max_steps)
        new_features = frozenset(corpus.unseen(features)) if observer else frozenset()
        size_before = len(corpus)
        if corpus.observe(features) and mode == "guided":
            corpus.add(candidate)
        known_before = len(bugs)
        for violation in check(candidate, trace):
            known = bugs.get(violation.signature)
            bugs[violation.signature] = (
                replace(known, hits=known.hits + 1)
                if known
                else Bug(violation, index, candidate, trace)
            )
        if observer:
            observer(
                Execution(
                    index,
                    candidate,
                    trace,
                    new_features,
                    corpus.feature_count,
                    len(corpus) > size_before,
                    len(corpus),
                    tuple(bugs.values())[known_before:],
                    len(bugs),
                )
            )

    return FuzzResult(
        mode=mode,
        seed=seed,
        executions=execs,
        bugs=tuple(bugs.values()),
        corpus=corpus.entries,
        coverage=corpus.feature_count,
    )
