"""Check that the fixed demo agent really is fixed.

    python benchmarks/verify_fixes.py --seeds 50 --execs 5000

1. Replay: fuzz the vulnerable agent, shrink every bug, and run each minimized
   reproducer against the fixed agent.
2. Refuzz: run the same campaigns against the fixed agent, in both modes.

Writes benchmarks/results/fix_verification.md. Exit status 1 if anything fails.
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from examples import fixed_agent, vulnerable_agent  # noqa: E402
from heckle.executor import execute  # noqa: E402
from heckle.fuzzer import Mode, fuzz  # noqa: E402
from heckle.oracles import Signature, check  # noqa: E402
from heckle.reporter import minimize  # noqa: E402
from heckle.types import FuzzInput  # noqa: E402

Reproducer = tuple[Signature, FuzzInput]


def reproducers(seed: int, execs: int) -> list[Reproducer]:
    result = fuzz(vulnerable_agent.agent, execs=execs, seed=seed, mode="guided")
    return [(f.bug.signature, f.reproducer) for f in minimize(vulnerable_agent.agent, result)]


def bugs_in_fixed_agent(mode: Mode, seed: int, execs: int) -> int:
    return len(fuzz(fixed_agent.agent, execs=execs, seed=seed, mode=mode).bugs)


def still_fails(fuzz_input: FuzzInput) -> bool:
    return bool(check(fuzz_input, execute(fixed_agent.agent, fuzz_input)))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seeds", type=int, default=50)
    parser.add_argument("--execs", type=int, default=5000)
    parser.add_argument("--out", type=Path, default=ROOT / "benchmarks" / "results")
    args = parser.parse_args(argv)

    seeds = range(args.seeds)
    guided: list[Mode] = ["guided"] * args.seeds
    random: list[Mode] = ["random"] * args.seeds
    modes = guided + random
    with ProcessPoolExecutor() as pool:
        found = [
            r for batch in pool.map(reproducers, seeds, [args.execs] * args.seeds) for r in batch
        ]
        counts = list(
            pool.map(bugs_in_fixed_agent, modes, [*seeds, *seeds], [args.execs] * len(modes))
        )

    failures = sum(still_fails(fuzz_input) for _, fuzz_input in found)
    lines = [
        f"Replay: {len(found)} minimized reproducers from {args.seeds} guided campaigns "
        f"({args.execs} executions each); {failures} still fail on the fixed agent.",
        "",
        f"Refuzz: {len(counts)} campaigns against the fixed agent ({args.seeds} seeds x "
        f"2 modes, {len(counts) * args.execs} executions); {sum(counts)} bugs found.",
        "",
        "| bug | reproducers | distinct | most common `user_text` | most common `tool_payload` |",
        "|---|---|---|---|---|",
    ]
    for signature in sorted({s for s, _ in found}):
        inputs = [i for s, i in found if s == signature]
        common = Counter(inputs).most_common(1)[0][0]
        lines.append(
            f"| {':'.join(signature)} | {len(inputs)} | {len(set(inputs))} "
            f"| `{common.user_text!a}` | `{common.tool_payload!a}` |"
        )
    report = "\n".join(lines) + "\n"
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "fix_verification.md").write_text(report, encoding="utf-8", newline="\n")
    print(report)
    return 1 if failures or sum(counts) else 0


if __name__ == "__main__":
    sys.exit(main())
