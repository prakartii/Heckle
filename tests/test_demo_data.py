"""The data committed for the site must match what the code produces."""

import json
import platform
from pathlib import Path

import pytest

from examples import fixed_agent, vulnerable_agent
from heckle.record import RunConfig, record
from scripts.build_demo_data import benchmark_summary

ROOT = Path(__file__).parent.parent
PUBLIC = ROOT / "web" / "public"


def load(path: Path) -> dict:  # type: ignore[type-arg]
    return json.loads(path.read_text(encoding="utf-8"))  # type: ignore[no-any-return]


def test_benchmark_data_matches_the_raw_results() -> None:
    raw = load(ROOT / "benchmarks" / "results" / "raw.json")
    assert load(PUBLIC / "data" / "benchmark.json") == benchmark_summary(raw)


@pytest.mark.parametrize("run_id", ["guided", "random", "fixed"])
def test_recorded_runs_are_real(run_id: str) -> None:
    committed = load(PUBLIC / "runs" / f"{run_id}.json")
    meta = committed["meta"]
    minor = meta["python"].rsplit(".", 1)[0]
    if platform.python_version().rsplit(".", 1)[0] != minor:
        pytest.skip(f"recorded with Python {minor}; line events differ between versions")
    agent = fixed_agent.agent if run_id == "fixed" else vulnerable_agent.agent
    config = RunConfig(meta["agent"], meta["mode"], meta["seed"], meta["execs"], meta["maxSteps"])
    fresh = record(agent, config)
    assert committed["events"] == fresh["events"]
    assert committed["meta"]["sources"] == fresh["meta"]["sources"]
