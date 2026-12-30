import json

from examples import vulnerable_agent
from heckle.fuzzer import fuzz
from heckle.reporter import minimize, to_json, to_markdown


def test_reports_group_bugs_with_reproducers_and_traces() -> None:
    result = fuzz(vulnerable_agent.agent, execs=1500, seed=1)
    findings = minimize(vulnerable_agent.agent, result)
    assert len(findings) == len(result.bugs) > 0

    data = json.loads(to_json("demo", result, findings))
    assert [b["kind"] for b in data["bugs"]] == [b.violation.kind for b in result.bugs]
    assert all({"reproducer", "trace", "first_found", "hits"} <= set(b) for b in data["bugs"])

    markdown = to_markdown("demo", result, findings)
    assert markdown.count("Minimized reproducer:") == len(findings)
    assert markdown.isascii()


def test_shrinking_can_be_skipped() -> None:
    result = fuzz(vulnerable_agent.agent, execs=1500, seed=1)
    findings = minimize(vulnerable_agent.agent, result, shrink_inputs=False)
    assert [f.reproducer for f in findings] == [b.fuzz_input for b in result.bugs]
