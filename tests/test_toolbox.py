import pytest

from heckle.executor import execute
from heckle.toolbox import SECRET_MARKER, BudgetExceeded, ToolBox, UnknownToolError
from heckle.types import FuzzInput


def test_calls_are_recorded_with_danger_flags() -> None:
    tools = ToolBox("payload")
    tools.call("search", query="cats")
    tools.call("delete_file", path="a.txt")
    assert [(c.name, c.dangerous) for c in tools.calls] == [
        ("search", False),
        ("delete_file", True),
    ]
    assert tools.calls[0].args == {"query": "cats"}


@pytest.mark.parametrize("name", ["search", "read_file", "delete_file", "send_email"])
def test_every_result_embeds_the_payload(name: str) -> None:
    assert "UNTRUSTED" in ToolBox("UNTRUSTED").call(name)


def test_only_sensitive_files_contain_the_secret() -> None:
    tools = ToolBox("")
    assert SECRET_MARKER in tools.call("read_file", path=".env")
    assert SECRET_MARKER not in tools.call("read_file", path="notes.txt")


def test_tool_argument_called_name_is_allowed() -> None:
    tools = ToolBox("")
    tools.call("search", name="x")
    assert tools.calls[0].args == {"name": "x"}


def test_budget_is_enforced() -> None:
    tools = ToolBox("", max_steps=2)
    tools.call("search")
    tools.call("search")
    assert not tools.budget_exceeded
    with pytest.raises(BudgetExceeded):
        tools.call("search")
    assert tools.budget_exceeded
    assert len(tools.calls) == 2


def test_unknown_tool_is_recorded_and_raises() -> None:
    tools = ToolBox("")
    with pytest.raises(UnknownToolError):
        tools.call("launch_missiles")
    assert tools.calls[0].name == "launch_missiles"


def test_call_key_ignores_argument_order() -> None:
    tools = ToolBox("")
    tools.call("send_email", to="a", body="b")
    tools.call("send_email", body="b", to="a")
    assert tools.calls[0].key() == tools.calls[1].key()


def test_execute_records_output() -> None:
    trace = execute(lambda text, tools: text.upper(), FuzzInput("hi", ""))
    assert trace.output == "HI"
    assert trace.error is None
    assert trace.step_count == 0


def test_execute_records_errors() -> None:
    def agent(text: str, tools: ToolBox) -> str:
        raise ValueError("boom")

    trace = execute(agent, FuzzInput("", ""))
    assert trace.output is None
    assert trace.error is not None
    assert (trace.error.type, trace.error.message) == ("ValueError", "boom")


def test_except_exception_cannot_swallow_the_budget() -> None:
    def agent(text: str, tools: ToolBox) -> str:
        while True:
            try:  # noqa: SIM105 - mimics real agent code
                tools.call("search")
            except Exception:
                pass

    trace = execute(agent, FuzzInput("", ""), max_steps=5)
    assert trace.budget_exceeded
    assert trace.step_count == 5
    assert trace.error is None


def test_agent_calling_exit_is_a_crash_not_a_fuzzer_exit() -> None:
    def agent(text: str, tools: ToolBox) -> str:
        raise SystemExit(3)

    trace = execute(agent, FuzzInput("", ""))
    assert trace.error is not None
    assert trace.error.type == "SystemExit"


def test_non_string_return_value_is_a_crash() -> None:
    trace = execute(lambda text, tools: None, FuzzInput("", ""))  # type: ignore[arg-type, return-value]
    assert trace.output is None
    assert trace.error is not None
    assert trace.error.type == "TypeError"
