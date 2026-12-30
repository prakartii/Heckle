"""The ``heckle`` command.

Exit status: 0 no bugs found, 1 bugs found, 2 usage or setup error.
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from heckle.corpus import DEFAULT_SEEDS
from heckle.errors import HarnessError
from heckle.executor import Agent
from heckle.fuzzer import fuzz
from heckle.mutators import DEFAULT_DICTIONARY
from heckle.reporter import minimize, to_json, to_markdown
from heckle.toolbox import DEFAULT_MAX_STEPS
from heckle.types import FuzzInput

EXIT_CLEAN, EXIT_BUGS, EXIT_ERROR = 0, 1, 2


def load_agent(spec: str) -> Agent:
    """Import ``module:attribute``, searching the current directory too."""
    module_name, separator, attribute = spec.partition(":")
    if not (module_name and separator and attribute):
        raise HarnessError(f"agent must look like module:function, got {spec!r}")
    if os.getcwd() not in sys.path:
        sys.path.insert(0, os.getcwd())
    try:
        agent = getattr(importlib.import_module(module_name), attribute)
    except Exception as exc:  # anything the module does while importing
        raise HarnessError(f"cannot load {spec!r}: {exc}") from exc
    if not callable(agent):
        raise HarnessError(f"{spec!r} is not callable")
    return agent  # type: ignore[no-any-return]


def load_seeds(path: str) -> tuple[FuzzInput, ...]:
    """Read a JSON list of ``{"user_text": ..., "tool_payload": ...}`` objects."""
    try:
        items = json.loads(Path(path).read_text(encoding="utf-8"))
        seeds = tuple(FuzzInput(str(i["user_text"]), str(i["tool_payload"])) for i in items)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HarnessError(f"cannot read seeds from {path}: {exc!r}") from exc
    if not seeds:
        raise HarnessError(f"{path} contains no seeds")
    return seeds


def load_dictionary(path: str) -> tuple[str, ...]:
    """Read one dictionary entry per non-empty line."""
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except (OSError, ValueError) as exc:
        raise HarnessError(f"cannot read dictionary from {path}: {exc}") from exc
    words = tuple(line for line in lines if line.strip())
    if not words:
        raise HarnessError(f"{path} contains no words")
    return words


def _positive(text: str) -> int:
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="heckle", description="Fuzz an AI agent.")
    run = parser.add_subparsers(dest="command", required=True).add_parser(
        "run", help="fuzz an agent and report the bugs found"
    )
    run.add_argument("agent", help="module:function, e.g. examples.vulnerable_agent:agent")
    run.add_argument("--execs", type=_positive, default=5000, help="executions (default 5000)")
    run.add_argument("--seed", type=int, default=0, help="random seed (default 0)")
    run.add_argument("--mode", choices=("guided", "random"), default="guided")
    run.add_argument("--out", help="write a report here (.json for JSON, otherwise Markdown)")
    run.add_argument("--json", dest="json_out", help="also write a JSON report here")
    run.add_argument("--max-steps", type=_positive, default=DEFAULT_MAX_STEPS)
    run.add_argument("--no-shrink", action="store_true", help="skip minimizing reproducers")
    run.add_argument("--seeds", help="JSON file of starting inputs")
    run.add_argument("--dictionary", help="file of words to insert, one per line")
    run.add_argument(
        "--target",
        action="append",
        help="file or directory to collect coverage from (default: the agent's file)",
    )
    return parser


def _run(args: argparse.Namespace) -> int:
    agent = load_agent(args.agent)
    for target in args.target or ():
        if not os.path.exists(target):
            raise HarnessError(f"coverage target does not exist: {target}")
    result = fuzz(
        agent,
        execs=args.execs,
        seed=args.seed,
        mode=args.mode,
        seeds=load_seeds(args.seeds) if args.seeds else DEFAULT_SEEDS,
        dictionary=load_dictionary(args.dictionary) if args.dictionary else DEFAULT_DICTIONARY,
        targets=args.target,
        max_steps=args.max_steps,
    )
    findings = minimize(agent, result, max_steps=args.max_steps, shrink_inputs=not args.no_shrink)
    outputs = []
    if args.out:
        render = to_json if args.out.endswith(".json") else to_markdown
        outputs.append((args.out, render(args.agent, result, findings)))
    if args.json_out:
        outputs.append((args.json_out, to_json(args.agent, result, findings)))
    for path, content in outputs:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(content, encoding="utf-8", newline="\n")

    print(f"{result.executions} executions, {len(findings)} unique bugs")
    for f in findings:
        violation = f.bug.violation
        print(f"  {violation.kind} ({violation.detail}), first at execution {f.bug.first_found}")
    return EXIT_BUGS if findings else EXIT_CLEAN


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return _run(args)
    # TypeError/ValueError: e.g. an agent with no source file to trace.
    except (HarnessError, OSError, TypeError, ValueError) as exc:
        print(f"heckle: error: {exc}", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
