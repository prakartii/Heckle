"""Coverage feedback: target line coverage plus tool-transition edges."""

from __future__ import annotations

import inspect
import os
import sys
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from itertools import pairwise
from types import FrameType
from typing import Any

from heckle.types import ToolCall

#: A coverage feature: ("line", file, number) or ("edge", previous_tool, tool).
Feature = tuple[str, str, int | str]

START = "<start>"


def _normalize(path: str) -> str:
    return os.path.normcase(os.path.abspath(path))


def source_file_of(agent: Callable[..., object]) -> str:
    """Return the source file that defines ``agent`` (a function or callable object)."""
    target: Any = inspect.unwrap(agent)
    if not inspect.isroutine(target):
        target = type(target)
    path = inspect.getsourcefile(target)
    if path is None:
        raise ValueError(f"cannot locate the source file of {agent!r}")
    return path


def tool_edges(calls: Iterable[ToolCall]) -> frozenset[Feature]:
    names = [START, *(call.name for call in calls)]
    return frozenset(("edge", a, b) for a, b in pairwise(names))


class LineTracer:
    """Collects the lines executed in target files (a file or a directory each)."""

    def __init__(self, targets: Iterable[str]) -> None:
        self._targets = tuple(_normalize(t) for t in targets)
        self._wanted: dict[str, bool] = {}

    def _is_target(self, filename: str) -> bool:
        wanted = self._wanted.get(filename)
        if wanted is None:
            path = _normalize(filename)
            wanted = any(path == t or path.startswith(t + os.sep) for t in self._targets)
            self._wanted[filename] = wanted
        return wanted

    @contextmanager
    def measure(self) -> Iterator[set[Feature]]:
        """Trace the enclosed block, yielding the set of lines it fills in."""
        hits: set[Feature] = set()

        def local(frame: FrameType, event: str, arg: object) -> Any:
            if event == "line":
                hits.add(("line", frame.f_code.co_filename, frame.f_lineno))
            return local

        def dispatch(frame: FrameType, event: str, arg: object) -> Any:
            return local if self._is_target(frame.f_code.co_filename) else None

        previous = sys.gettrace()
        sys.settrace(dispatch)
        try:
            yield hits
        finally:
            sys.settrace(previous)
