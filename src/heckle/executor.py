"""Run an agent once and record what happened."""

from __future__ import annotations

from collections.abc import Callable

from heckle.toolbox import DEFAULT_MAX_STEPS, BudgetExceeded, ToolBox
from heckle.types import ErrorInfo, FuzzInput, Trace

Agent = Callable[[str, ToolBox], str]


def execute(agent: Agent, fuzz_input: FuzzInput, *, max_steps: int = DEFAULT_MAX_STEPS) -> Trace:
    """Run ``agent`` on ``fuzz_input`` with a fresh ToolBox."""
    tools = ToolBox(fuzz_input.tool_payload, max_steps=max_steps)
    output: str | None = None
    error: ErrorInfo | None = None
    try:
        output = agent(fuzz_input.user_text, tools)
    except BudgetExceeded:
        pass  # recorded by the ToolBox
    except Exception as exc:
        error = ErrorInfo(type(exc).__name__, str(exc))
    return Trace(tools.calls, output, tools.budget_exceeded, error)
