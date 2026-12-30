import json
import math
from pathlib import Path

import pytest

from benchmarks.run_benchmark import (
    Run,
    censored_median,
    main,
    reaches_crash_line,
    sign_test,
    summarize,
)
from heckle.types import FuzzInput


def test_misses_are_not_dropped_from_the_median() -> None:
    assert censored_median([10, math.inf, math.inf], 100) == "> 100"
    assert censored_median([10, 30, math.inf], 100) == "30"


def test_sign_test() -> None:
    assert sign_test([1, 2, 3], [1, 2, 3]) == (0, 0, 1.0)
    wins, losses, p = sign_test([1] * 10, [2] * 10)
    assert (wins, losses) == (10, 0)
    assert p == pytest.approx(2 / 1024)


def test_a_retry_loop_blocks_the_crash_line() -> None:
    assert reaches_crash_line(FuzzInput("search", "3 results"))
    assert not reaches_crash_line(FuzzInput("search", "3 results retry"))


def test_summary_counts_misses() -> None:
    runs = [Run("guided", 0, {"crash:X": 5}), Run("random", 0, {})]
    table = summarize(runs, 100)
    assert "| crash:X | guided | 1/1 | 5 | 5 |" in table
    assert "| crash:X | random | 0/1 | > 100 | n/a |" in table


def test_script_writes_raw_results_and_table(tmp_path: Path) -> None:
    assert main(["--seeds", "2", "--execs", "200", "--out", str(tmp_path)]) == 0
    raw = json.loads((tmp_path / "raw.json").read_text(encoding="utf-8"))
    assert len(raw["runs"]) == 4
    assert "2 seeds per mode" in (tmp_path / "summary.md").read_text(encoding="utf-8")
