"""Delta debugging: reduce a failing input while it keeps failing the same way."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import replace
from typing import TypeVar

from heckle.executor import Agent, execute
from heckle.oracles import Signature, check
from heckle.toolbox import DEFAULT_MAX_STEPS
from heckle.types import FuzzInput

T = TypeVar("T")

FIELDS = ("tool_payload", "user_text")


def ddmin(items: Sequence[T], fails: Callable[[list[T]], bool]) -> list[T]:
    """Return a sublist that still fails and from which no single item can go.

    ``fails(list(items))`` must be true on entry.
    """
    current = list(items)
    if fails([]):
        return []
    chunks = 2
    while len(current) >= 2:
        size = len(current) / chunks
        bounds = [(round(i * size), round((i + 1) * size)) for i in range(chunks)]
        for start, end in bounds:
            complement = current[:start] + current[end:]
            if fails(complement):
                current = complement
                chunks = max(chunks - 1, 2)
                break
        else:
            if chunks >= len(current):
                break
            chunks = min(len(current), chunks * 2)
    return current


def reproduces(agent: Agent, fuzz_input: FuzzInput, signature: Signature, max_steps: int) -> bool:
    trace = execute(agent, fuzz_input, max_steps=max_steps)
    return any(v.signature == signature for v in check(fuzz_input, trace))


#: Called with (field, unit, text) each time a smaller ``text`` still fails.
StepObserver = Callable[[str, str, str], None]


def _shrink_text(
    text: str, fails: Callable[[str], bool], accepted: Callable[[str, str], None]
) -> str:
    def check_unit(unit: str, candidate: str) -> bool:
        failed = fails(candidate)
        if failed:
            accepted(unit, candidate)
        return failed

    text = " ".join(ddmin(text.split(" "), lambda words: check_unit("word", " ".join(words))))
    return "".join(ddmin(list(text), lambda chars: check_unit("char", "".join(chars))))


def shrink(
    agent: Agent,
    fuzz_input: FuzzInput,
    signature: Signature,
    *,
    max_steps: int = DEFAULT_MAX_STEPS,
    on_step: StepObserver | None = None,
) -> FuzzInput:
    """Minimize both fields of ``fuzz_input`` while ``signature`` still occurs."""
    if not reproduces(agent, fuzz_input, signature, max_steps):
        raise ValueError(f"input does not reproduce {signature}")
    current = fuzz_input
    while True:
        previous = current
        for field in FIELDS:

            def fails(text: str, field: str = field, base: FuzzInput = current) -> bool:
                candidate = replace(base, **{field: text})
                return reproduces(agent, candidate, signature, max_steps)

            seen = [getattr(current, field)]

            def accepted(unit: str, text: str, field: str = field, seen: list[str] = seen) -> None:
                if on_step and text != seen[-1]:
                    seen.append(text)
                    on_step(field, unit, text)

            shrunk = _shrink_text(seen[0], fails, accepted)
            current = replace(current, **{field: shrunk})
        if current == previous:
            return current
