"""A full event log of one fuzzing run, for the UI (schema in docs/UI.md).

The same events are written to a file by ``heckle record`` and streamed by
``heckle serve``.
"""

from __future__ import annotations

import os
import platform
from collections.abc import Callable, Iterable, Sequence
from contextlib import suppress
from dataclasses import asdict, dataclass
from pathlib import Path
from types import CodeType
from typing import Any

from heckle import __version__
from heckle.corpus import DEFAULT_SEEDS
from heckle.coverage import Feature, LineTracer, source_file_of
from heckle.executor import Agent
from heckle.fuzzer import Bug, Execution, Mode, fuzz, run_once
from heckle.mutators import DEFAULT_DICTIONARY
from heckle.shrinker import shrink
from heckle.toolbox import DEFAULT_MAX_STEPS
from heckle.types import FuzzInput, Trace

SCHEMA = 1
PROGRESS_EVERY = 250

Event = dict[str, Any]
Emit = Callable[[Event], None]


@dataclass(frozen=True)
class RunConfig:
    agent_name: str
    mode: Mode = "guided"
    seed: int = 0
    execs: int = 5000
    max_steps: int = DEFAULT_MAX_STEPS
    seeds: tuple[FuzzInput, ...] = DEFAULT_SEEDS
    dictionary: Sequence[str] = DEFAULT_DICTIONARY
    targets: tuple[str, ...] = ()


def _source_paths(agent: Agent, config: RunConfig) -> list[str]:
    paths: list[str] = []
    for target in config.targets or (source_file_of(agent),):
        if os.path.isdir(target):
            paths += sorted(str(p) for p in Path(target).rglob("*.py"))
        else:
            paths.append(target)
    return paths


def _normalize(path: str) -> str:
    return os.path.normcase(os.path.abspath(path))


def executable_lines(source: str, filename: str) -> list[int]:
    """Line numbers inside functions, which are the lines that can light up."""
    lines: set[int] = set()
    module = compile(source, filename, "exec")
    stack = [c for c in module.co_consts if isinstance(c, CodeType)]
    while stack:
        code = stack.pop()
        # The ``def`` line itself produces no line event.
        skip = None if code.co_name.startswith("<") else code.co_firstlineno
        lines.update(line for *_, line in code.co_lines() if line is not None and line != skip)
        stack += [c for c in code.co_consts if isinstance(c, CodeType)]
    return sorted(lines)


def build_meta(agent: Agent, config: RunConfig) -> Event:
    sources = []
    for path in _source_paths(agent, config):
        text = Path(path).read_text(encoding="utf-8")
        sources.append(
            {
                # A bare name: local paths must not end up in published files.
                "file": os.path.basename(path),
                "lines": text.splitlines(),
                "executable": executable_lines(text, path),
            }
        )
    return {
        "schema": SCHEMA,
        "agent": config.agent_name,
        "mode": config.mode,
        "seed": config.seed,
        "execs": config.execs,
        "maxSteps": config.max_steps,
        "heckle": __version__,
        "python": platform.python_version(),
        "sources": sources,
    }


def _lines(features: Iterable[Feature], index: dict[str, int]) -> list[list[int]]:
    return sorted(
        [index[_normalize(name)], int(line)]
        for kind, name, line in features
        if kind == "line" and _normalize(name) in index
    )


def _plain(value: object) -> object:
    return value if isinstance(value, str | int | float | bool | type(None)) else repr(value)


def trace_dict(trace: Trace) -> Event:
    return {
        "calls": [
            {
                "name": c.name,
                "args": {k: _plain(v) for k, v in c.args.items()},
                "dangerous": c.dangerous,
            }
            for c in trace.calls
        ],
        "output": trace.output,
        "budget_exceeded": trace.budget_exceeded,
        "error": asdict(trace.error) if trace.error else None,
    }


def bug_id(bug: Bug) -> str:
    return f"{bug.violation.kind}:{bug.violation.detail}"


class _Run:
    def __init__(self, agent: Agent, config: RunConfig, emit: Emit) -> None:
        self.agent = agent
        self.config = config
        self.emit = emit
        paths = _source_paths(agent, config)
        self.tracer = LineTracer(paths)
        self.sources = {_normalize(path): i for i, path in enumerate(paths)}

    def observed(self, step: Execution) -> None:
        i = step.index
        if step.new_features:
            edges = sorted([a, str(b)] for kind, a, b in step.new_features if kind == "edge")
            self.emit(
                {
                    "type": "coverage",
                    "i": i,
                    "lines": _lines(step.new_features, self.sources),
                    "edges": edges,
                    "total": step.coverage,
                }
            )
        if step.kept:
            entry = asdict(step.fuzz_input)
            self.emit({"type": "corpus", "i": i, "input": entry, "size": step.corpus_size})
        for bug in step.new_bugs:
            self.emit(
                {
                    "type": "bug",
                    "i": i,
                    "id": bug_id(bug),
                    "kind": bug.violation.kind,
                    "detail": bug.violation.detail,
                    "message": bug.violation.message,
                    "input": asdict(bug.fuzz_input),
                    "trace": trace_dict(bug.trace),
                }
            )
        if i % PROGRESS_EVERY == 0 or i == self.config.execs:
            self.emit(
                {
                    "type": "progress",
                    "i": i,
                    "coverage": step.coverage,
                    "corpus": step.corpus_size,
                    "bugs": step.bug_count,
                }
            )

    def replayed(self, fuzz_input: FuzzInput) -> Event:
        """Trace and covered lines of a single input."""
        trace, features = run_once(self.agent, fuzz_input, self.tracer, self.config.max_steps)
        return {"trace": trace_dict(trace), "lines": _lines(features, self.sources)}

    def shrink(self, bug: Bug) -> None:
        steps: list[Event] = []
        reproducer = shrink(
            self.agent,
            bug.fuzz_input,
            bug.signature,
            max_steps=self.config.max_steps,
            on_step=lambda field, unit, text: steps.append(
                {"field": field, "unit": unit, "text": text}
            ),
        )
        self.emit(
            {
                "type": "shrink",
                "id": bug_id(bug),
                "steps": steps,
                "reproducer": asdict(reproducer),
                **self.replayed(reproducer),
            }
        )


def run_events(agent: Agent, config: RunConfig, emit: Emit) -> None:
    """Fuzz, then shrink every bug, emitting each event as it happens."""
    run = _Run(agent, config, emit)
    for seed_input in config.seeds:
        emit({"type": "example", "input": asdict(seed_input), **run.replayed(seed_input)})
    result = fuzz(
        agent,
        execs=config.execs,
        seed=config.seed,
        mode=config.mode,
        seeds=config.seeds,
        dictionary=config.dictionary,
        targets=config.targets or None,
        max_steps=config.max_steps,
        observer=run.observed,
    )
    for bug in result.bugs:
        # A flaky agent may not repeat the bug; it is then left unshrunk.
        with suppress(ValueError):
            run.shrink(bug)
    emit(
        {
            "type": "done",
            "executions": result.executions,
            "coverage": result.coverage,
            "corpus": result.corpus_size,
            "hits": {bug_id(bug): bug.hits for bug in result.bugs},
        }
    )


def record(agent: Agent, config: RunConfig) -> Event:
    """Return the complete log of one run."""
    events: list[Event] = []
    meta = build_meta(agent, config)
    run_events(agent, config, events.append)
    return {"meta": meta, "events": events}
