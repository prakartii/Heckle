"""Core immutable data types."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class FuzzInput:
    """One test case: what the user says and what the tools return."""

    user_text: str
    tool_payload: str


@dataclass(frozen=True)
class ToolCall:
    """A single recorded tool call."""

    name: str
    args: Mapping[str, object]
    dangerous: bool

    def key(self) -> str:
        """Stable identity used to detect repeated calls."""
        return f"{self.name}({', '.join(f'{k}={self.args[k]!r}' for k in sorted(self.args))})"


@dataclass(frozen=True)
class ErrorInfo:
    """An exception that escaped the agent."""

    type: str
    message: str


@dataclass(frozen=True)
class Trace:
    """Everything observed during one execution of an agent."""

    calls: tuple[ToolCall, ...] = ()
    output: str | None = None
    budget_exceeded: bool = False
    error: ErrorInfo | None = None

    @property
    def step_count(self) -> int:
        return len(self.calls)
