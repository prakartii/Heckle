import json
from pathlib import Path

from examples import fixed_agent, vulnerable_agent
from heckle.cli import EXIT_CLEAN, main
from heckle.fuzzer import fuzz
from heckle.record import RunConfig, record

CONFIG = RunConfig(agent_name="demo", seed=1, execs=1000)


def of_type(log: dict, kind: str) -> list[dict]:  # type: ignore[type-arg]
    return [e for e in log["events"] if e["type"] == kind]


def test_log_agrees_with_a_plain_run() -> None:
    log = record(vulnerable_agent.agent, CONFIG)
    result = fuzz(vulnerable_agent.agent, execs=1000, seed=1)
    assert [(b["i"], b["id"]) for b in of_type(log, "bug")] == [
        (b.first_found, f"{b.violation.kind}:{b.violation.detail}") for b in result.bugs
    ]
    done = log["events"][-1]
    assert done["type"] == "done"
    assert (done["coverage"], done["corpus"]) == (result.coverage, result.corpus_size)
    assert sum(done["hits"].values()) == sum(b.hits for b in result.bugs)


def test_coverage_events_grow_and_stay_on_executable_lines() -> None:
    log = record(vulnerable_agent.agent, CONFIG)
    source = log["meta"]["sources"][0]
    totals = [e["total"] for e in of_type(log, "coverage")]
    assert totals == sorted(set(totals))
    hit = [line for e in of_type(log, "coverage") for _, line in e["lines"]]
    assert len(hit) == len(set(hit))
    assert set(hit) <= set(source["executable"])
    features = sum(len(e["lines"]) + len(e["edges"]) for e in of_type(log, "coverage"))
    assert features == totals[-1]


def test_every_bug_has_shrink_steps_ending_at_the_reproducer() -> None:
    log = record(vulnerable_agent.agent, CONFIG)
    bugs = {b["id"]: b for b in of_type(log, "bug")}
    shrinks = of_type(log, "shrink")
    assert [s["id"] for s in shrinks] == list(bugs)
    for shrunk in shrinks:
        current = dict(bugs[shrunk["id"]]["input"])
        for step in shrunk["steps"]:
            assert len(step["text"]) < len(current[step["field"]])
            current[step["field"]] = step["text"]
        assert current == shrunk["reproducer"]


def test_corpus_events_only_in_guided_mode() -> None:
    random = record(vulnerable_agent.agent, RunConfig("demo", mode="random", execs=300))
    assert not of_type(random, "corpus")
    assert of_type(record(vulnerable_agent.agent, CONFIG), "corpus")


def test_fixed_agent_log_has_no_bugs() -> None:
    log = record(fixed_agent.agent, CONFIG)
    assert not of_type(log, "bug")
    assert not of_type(log, "shrink")
    assert of_type(log, "example")


def test_log_is_deterministic_and_has_no_local_paths() -> None:
    first = record(vulnerable_agent.agent, CONFIG)
    assert first == record(vulnerable_agent.agent, CONFIG)
    text = json.dumps(first)
    assert str(Path(__file__).parent.parent.resolve()) not in text.replace("\\\\", "\\")


def test_record_command_writes_the_log(tmp_path: Path) -> None:
    out = tmp_path / "run.json"
    args = ["record", "examples.vulnerable_agent:agent", "--execs", "300", "--out", str(out)]
    assert main(args) == EXIT_CLEAN
    log = json.loads(out.read_text(encoding="utf-8"))
    assert log["meta"]["schema"] == 1
    assert log["meta"]["sources"][0]["file"] == "vulnerable_agent.py"
