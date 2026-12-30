"""Write everything the static replay site shows, from real runs.

    python scripts/build_demo_data.py

Records three runs into web/public/runs/ and summarizes the committed benchmark
(benchmarks/results/raw.json) into web/public/data/benchmark.json.
"""

from __future__ import annotations

import json
import math
import statistics
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from benchmarks.run_benchmark import (  # noqa: E402
    MODES,
    Run,
    bug_values,
    censored_median,
    first_bug_values,
    mean_of_found,
    sign_test,
)
from examples import fixed_agent, vulnerable_agent  # noqa: E402
from heckle.record import RunConfig, record  # noqa: E402

PUBLIC = ROOT / "web" / "public"
SEED, EXECS = 1, 5000
RUNS = (
    ("guided", "Vulnerable agent, guided", vulnerable_agent, "guided"),
    ("random", "Vulnerable agent, random", vulnerable_agent, "random"),
    ("fixed", "Fixed agent, guided", fixed_agent, "guided"),
)


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(value, separators=(",", ":")) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")


def benchmark_summary(raw: dict[str, Any]) -> dict[str, Any]:
    """The numbers in benchmarks/results/summary.md, as data for the UI."""
    runs = [Run(**run) for run in raw["runs"]]
    budget = raw["meta"]["execs"]
    bugs = sorted({bug for run in runs for bug in run.first_found})

    def stats(values: list[float]) -> dict[str, Any]:
        return {
            "found": sum(v != math.inf for v in values),
            "median": censored_median(values, budget),
            "mean": mean_of_found(values),
            "values": [None if v == math.inf else v for v in values],
        }

    def measure(name: str, values: list[list[float]]) -> dict[str, Any]:
        wins, losses, p = sign_test(*values)
        return {
            "name": name,
            **{mode: stats(v) for mode, v in zip(MODES, values, strict=True)},
            "guidedWins": wins,
            "randomWins": losses,
            "p": float(f"{p:.2g}"),
        }

    modes = {}
    for mode in MODES:
        mine = [run for run in runs if run.mode == mode]
        counts = [len(run.first_found) for run in mine]
        modes[mode] = {
            "bugsMean": round(statistics.fmean(counts), 2),
            "bugsMedian": statistics.median(counts),
            "complete": sum(count == len(bugs) for count in counts),
            "runs": len(counts),
            "crashReady": round(statistics.fmean(run.crash_ready for run in mine), 4),
        }
    return {
        "meta": raw["meta"],
        "modes": modes,
        "firstBug": measure("first bug", [first_bug_values(runs, m) for m in MODES]),
        "bugs": [measure(bug, [bug_values(runs, m, bug) for m in MODES]) for bug in bugs],
    }


def main() -> int:
    index = []
    for run_id, label, module, mode in RUNS:
        name = f"examples.{module.__name__.rsplit('.', 1)[-1]}:agent"
        config = RunConfig(agent_name=name, mode=mode, seed=SEED, execs=EXECS)  # type: ignore[arg-type]
        write_json(PUBLIC / "runs" / f"{run_id}.json", record(module.agent, config))
        index.append({"id": run_id, "label": label, "file": f"{run_id}.json"})
    write_json(PUBLIC / "runs" / "index.json", index)
    raw = json.loads((ROOT / "benchmarks" / "results" / "raw.json").read_text(encoding="utf-8"))
    write_json(PUBLIC / "data" / "benchmark.json", benchmark_summary(raw))
    return 0


if __name__ == "__main__":
    sys.exit(main())
