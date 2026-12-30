import os
import sys

import pytest

from heckle.coverage import START, LineTracer, source_file_of, tool_edges
from heckle.toolbox import ToolBox
from heckle.types import ToolCall
from tests.branchy_agent import branchy_agent


def lines_for(text: str, tracer: LineTracer) -> set[int | str]:
    with tracer.measure() as hits:
        branchy_agent(text, ToolBox(""))
    return {line for _, _, line in hits}


def test_different_branches_give_different_coverage() -> None:
    tracer = LineTracer([source_file_of(branchy_agent)])
    assert lines_for("search cats", tracer) != lines_for("hello", tracer)


def test_coverage_is_reset_and_repeatable() -> None:
    tracer = LineTracer([source_file_of(branchy_agent)])
    first = lines_for("hello", tracer)
    lines_for("search cats", tracer)
    assert lines_for("hello", tracer) == first


def test_only_target_files_are_traced() -> None:
    target = source_file_of(branchy_agent)
    with LineTracer([target]).measure() as hits:
        branchy_agent("search", ToolBox(""))
    assert {os.path.basename(path) for _, path, _ in hits} == {"branchy_agent.py"}


def test_a_directory_can_be_the_target() -> None:
    directory = os.path.dirname(source_file_of(branchy_agent))
    assert lines_for("hello", LineTracer([directory]))


def test_previous_tracer_is_restored_even_on_error() -> None:
    before = sys.gettrace()
    with pytest.raises(RuntimeError), LineTracer([__file__]).measure():
        raise RuntimeError
    assert sys.gettrace() is before


def test_source_file_of_callable_object() -> None:
    class Agent:
        def __call__(self, text: str, tools: ToolBox) -> str:
            return text

    assert source_file_of(Agent()) == __file__


def test_tool_edges() -> None:
    calls = [ToolCall("search", {}, False), ToolCall("delete_file", {}, True)]
    assert tool_edges(calls) == {("edge", START, "search"), ("edge", "search", "delete_file")}
    assert tool_edges([]) == frozenset()
