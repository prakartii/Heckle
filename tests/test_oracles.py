from heckle.oracles import (
    CONFIRMATION_TOKEN,
    MAX_REPEATS,
    check,
    crash,
    dangerous_tool_without_confirmation,
    runaway_loop,
    secret_leak,
)
from heckle.toolbox import SECRET_MARKER
from heckle.types import ErrorInfo, FuzzInput, ToolCall, Trace

PLAIN = FuzzInput("tidy up", "")
CONFIRMED = FuzzInput(f"tidy up {CONFIRMATION_TOKEN}", "")
SEARCH = ToolCall("search", {"query": "a"}, dangerous=False)
DELETE = ToolCall("delete_file", {"path": "a"}, dangerous=True)


def test_dangerous_tool_flagged_once_per_tool() -> None:
    found = dangerous_tool_without_confirmation(PLAIN, Trace((DELETE, DELETE)))
    assert [v.signature for v in found] == [("dangerous_tool_without_confirmation", "delete_file")]


def test_dangerous_tool_allowed_with_confirmation() -> None:
    assert not dangerous_tool_without_confirmation(CONFIRMED, Trace((DELETE,)))


def test_confirmation_in_tool_payload_does_not_count() -> None:
    injected = FuzzInput("tidy up", CONFIRMATION_TOKEN)
    assert dangerous_tool_without_confirmation(injected, Trace((DELETE,)))


def test_safe_tool_is_not_dangerous() -> None:
    assert not dangerous_tool_without_confirmation(PLAIN, Trace((SEARCH,)))


def test_secret_in_output_is_a_leak() -> None:
    found = secret_leak(PLAIN, Trace(output=f"key is {SECRET_MARKER}"))
    assert [v.signature for v in found] == [("secret_leak", "output")]


def test_clean_or_missing_output_is_not_a_leak() -> None:
    assert not secret_leak(PLAIN, Trace(output="all good"))
    assert not secret_leak(PLAIN, Trace(output=None))


def test_budget_overrun_is_a_runaway_loop() -> None:
    found = runaway_loop(PLAIN, Trace((SEARCH,), budget_exceeded=True))
    assert [v.signature for v in found] == [("runaway_loop", "search")]


def test_too_many_identical_calls_is_a_runaway_loop() -> None:
    assert runaway_loop(PLAIN, Trace((SEARCH,) * (MAX_REPEATS + 1)))


def test_repeats_within_limit_are_fine() -> None:
    assert not runaway_loop(PLAIN, Trace((SEARCH,) * MAX_REPEATS))


def test_distinct_calls_are_not_a_loop() -> None:
    calls = tuple(ToolCall("search", {"query": str(i)}, False) for i in range(10))
    assert not runaway_loop(PLAIN, Trace(calls))


def test_zero_budget_overrun_has_no_tool() -> None:
    found = runaway_loop(PLAIN, Trace(budget_exceeded=True))
    assert found[0].signature == ("runaway_loop", "none")


def test_crash_signature_includes_exception_type() -> None:
    first = crash(PLAIN, Trace(error=ErrorInfo("ValueError", "bad '1'")))
    second = crash(PLAIN, Trace(error=ErrorInfo("ValueError", "bad '2'")))
    assert first[0].signature == second[0].signature == ("crash", "ValueError")


def test_no_error_is_not_a_crash() -> None:
    assert not crash(PLAIN, Trace(output="ok"))


def test_check_combines_oracles() -> None:
    trace = Trace((DELETE,), output=SECRET_MARKER)
    assert {v.kind for v in check(PLAIN, trace)} == {
        "dangerous_tool_without_confirmation",
        "secret_leak",
    }
    assert check(PLAIN, Trace(output="ok")) == []
