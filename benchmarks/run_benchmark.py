"""Compare guided and random fuzzing on the vulnerable demo agent.

    python benchmarks/run_benchmark.py --seeds 50 --execs 5000

Writes raw per-run results to benchmarks/results/raw.json and a table to
benchmarks/results/summary.md.
"""

from __future__ import annotations

import argparse
import json
import math
import platform
import statistics
import subprocess
import sys
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from examples import vulnerable_agent  # noqa: E402
from heckle.coverage import LineTracer, source_file_of  # noqa: E402
from heckle.fuzzer import Mode, fuzz, run_once  # noqa: E402
from heckle.toolbox import DEFAULT_MAX_STEPS  # noqa: E402
from heckle.types import FuzzInput  # noqa: E402

MODES: tuple[Mode, ...] = ("guided", "random")
RESULTS = ROOT / "benchmarks" / "results"


@dataclass(frozen=True)
class Run:
    """One fuzzing campaign. ``first_found`` maps a bug to its execution index."""

    mode: Mode
    seed: int
    first_found: dict[str, int]
    #: Share of the final corpus that still gets to the demo agent's crashing line.
    crash_ready: float = 0.0


def reaches_crash_line(fuzz_input: FuzzInput) -> bool:
    """Whether the input runs ``int(word)``, the line the demo crash is on."""
    path = source_file_of(vulnerable_agent.agent)
    source = Path(path).read_text(encoding="utf-8").splitlines()
    target = next(n for n, line in enumerate(source, 1) if "total += int(word)" in line)
    _, features = run_once(
        vulnerable_agent.agent, fuzz_input, LineTracer([path]), DEFAULT_MAX_STEPS
    )
    return any(kind == "line" and line == target for kind, _, line in features)


def run_campaign(mode: Mode, seed: int, execs: int) -> Run:
    result = fuzz(vulnerable_agent.agent, execs=execs, seed=seed, mode=mode)
    found = {f"{b.violation.kind}:{b.violation.detail}": b.first_found for b in result.bugs}
    ready = sum(map(reaches_crash_line, result.corpus))
    return Run(mode, seed, found, ready / result.corpus_size)


def censored_median(values: Sequence[float], budget: int) -> str:
    """Median where a miss is ``math.inf``: unknown, but larger than the budget."""
    median = statistics.median(values)
    return f"> {budget}" if median > budget else f"{median:g}"


def mean_of_found(values: Sequence[float]) -> str:
    found = [v for v in values if v != math.inf]
    return f"{statistics.fmean(found):.0f}" if found else "n/a"


def sign_test(first: Sequence[float], second: Sequence[float]) -> tuple[int, int, float]:
    """Seed-by-seed wins for each side and the exact two-sided sign-test p-value."""
    wins = sum(a < b for a, b in zip(first, second, strict=True))
    losses = sum(a > b for a, b in zip(first, second, strict=True))
    n = wins + losses
    tail = sum(math.comb(n, k) for k in range(min(wins, losses) + 1))
    return wins, losses, min(1.0, 2 * tail / 2**n)


def bug_values(runs: Sequence[Run], mode: Mode, bug: str) -> list[float]:
    ordered = sorted((r for r in runs if r.mode == mode), key=lambda r: r.seed)
    return [r.first_found.get(bug, math.inf) for r in ordered]


def first_bug_values(runs: Sequence[Run], mode: Mode) -> list[float]:
    ordered = sorted((r for r in runs if r.mode == mode), key=lambda r: r.seed)
    return [min(r.first_found.values(), default=math.inf) for r in ordered]


def summarize(runs: Sequence[Run], budget: int) -> str:
    """Render the Markdown tables."""
    bugs = sorted({bug for run in runs for bug in run.first_found})
    seeds = len({run.seed for run in runs})
    lines = [
        f"{seeds} seeds per mode, {budget} executions per run.",
        "",
        "| mode | first bug: mean | first bug: median | bugs per run: mean "
        "| bugs per run: median | runs with every bug found by either mode |",
        "|---|---|---|---|---|---|",
    ]
    for mode in MODES:
        first = first_bug_values(runs, mode)
        counts = [len(r.first_found) for r in runs if r.mode == mode]
        complete = sum(count == len(bugs) for count in counts)
        lines.append(
            f"| {mode} | {mean_of_found(first)} | {censored_median(first, budget)} "
            f"| {statistics.fmean(counts):.2f} | {statistics.median(counts):g} "
            f"| {complete}/{len(counts)} |"
        )
    lines += [
        "",
        "Time to find each bug, in executions. A miss counts as larger than the budget "
        "in the median; the mean covers only the runs that found the bug.",
        "",
        "| bug | mode | found in | median | mean of found |",
        "|---|---|---|---|---|",
    ]
    for bug in bugs:
        for mode in MODES:
            values = bug_values(runs, mode, bug)
            found = sum(v != math.inf for v in values)
            lines.append(
                f"| {bug} | {mode} | {found}/{len(values)} "
                f"| {censored_median(values, budget)} | {mean_of_found(values)} |"
            )
    lines += [
        "",
        "Seed-by-seed comparison (lower index wins, equal results are ties), with a "
        "two-sided sign test.",
        "",
        "| measure | guided wins | random wins | p |",
        "|---|---|---|---|",
    ]
    measures = [("first bug", [first_bug_values(runs, m) for m in MODES])]
    measures += [(bug, [bug_values(runs, m, bug) for m in MODES]) for bug in bugs]
    for name, (guided, random) in measures:
        wins, losses, p = sign_test(guided, random)
        lines.append(f"| {name} | {wins} | {losses} | {p:.2g} |")
    lines += [
        "",
        "Diagnostic: mean share of the final parent pool that still reaches the line "
        "the demo crash is on (`total += int(word)`).",
        "",
        "| mode | share |",
        "|---|---|",
    ]
    for mode in MODES:
        share = statistics.fmean(r.crash_ready for r in runs if r.mode == mode)
        lines.append(f"| {mode} | {share:.0%} |")
    return "\n".join(lines) + "\n"


def _git_commit() -> str:
    done = subprocess.run(
        ["git", "describe", "--always", "--dirty"], cwd=ROOT, capture_output=True, text=True
    )
    return done.stdout.strip() or "unknown"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seeds", type=int, default=50)
    parser.add_argument("--execs", type=int, default=5000)
    parser.add_argument("--out", type=Path, default=RESULTS)
    args = parser.parse_args(argv)

    jobs = [(mode, seed) for mode in MODES for seed in range(args.seeds)]
    with ProcessPoolExecutor() as pool:
        runs = list(
            pool.map(
                run_campaign,
                [mode for mode, _ in jobs],
                [seed for _, seed in jobs],
                [args.execs] * len(jobs),
            )
        )

    meta = {
        "seeds": args.seeds,
        "execs": args.execs,
        "commit": _git_commit(),
        "python": platform.python_version(),
        "platform": platform.system(),
    }
    summary = summarize(runs, args.execs)
    args.out.mkdir(parents=True, exist_ok=True)
    raw = {"meta": meta, "runs": [asdict(run) for run in runs]}
    (args.out / "raw.json").write_text(
        json.dumps(raw, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    footer = f"\nProduced at commit `{meta['commit']}` with Python {meta['python']}.\n"
    (args.out / "summary.md").write_text(summary + footer, encoding="utf-8", newline="\n")
    print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
