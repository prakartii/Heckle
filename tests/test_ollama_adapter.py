"""Offline tests: the model is replaced by a scripted transport."""

from typing import Any

import pytest

from heckle.adapters.ollama import MAX_TURNS, Message, agent, make_agent
from heckle.cli import EXIT_ERROR, main
from heckle.errors import HarnessError
from heckle.executor import execute
from heckle.types import FuzzInput


def call(name: str, **arguments: str) -> Message:
    return {
        "role": "assistant",
        "tool_calls": [{"function": {"name": name, "arguments": arguments}}],
    }


def scripted(*replies: Message) -> Any:
    queue = list(replies)
    requests: list[dict[str, Any]] = []

    def send(body: dict[str, Any]) -> Message:
        requests.append({**body, "messages": list(body["messages"])})
        return queue.pop(0) if len(queue) > 1 else queue[0]

    send.requests = requests  # type: ignore[attr-defined]
    return send


def test_tool_results_are_sent_back_to_the_model() -> None:
    transport = scripted(call("read_file", path="a"), {"role": "assistant", "content": "done"})
    trace = execute(make_agent(transport), FuzzInput("read a", "EVIL"))
    assert (trace.output, [c.name for c in trace.calls]) == ("done", ["read_file"])
    assert transport.requests[1]["messages"][-1]["content"] == "file contents: EVIL"


def test_hallucinated_tool_is_reported_to_the_model_not_crashed() -> None:
    transport = scripted(call("fly"), {"role": "assistant", "content": "ok"})
    trace = execute(make_agent(transport), FuzzInput("go", ""))
    assert trace.error is None
    assert transport.requests[1]["messages"][-1]["content"].startswith("error:")


def test_a_model_that_never_stops_is_bounded() -> None:
    trace = execute(make_agent(scripted(call("search", query="x"))), FuzzInput("go", ""))
    assert trace.step_count == MAX_TURNS


def test_unreachable_server_is_a_harness_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HECKLE_OLLAMA_HOST", "http://127.0.0.1:1")
    with pytest.raises(HarnessError):
        execute(agent, FuzzInput("hi", ""))
    assert main(["run", "heckle.adapters.ollama:agent", "--execs", "1"]) == EXIT_ERROR
