"""Turn fuzzing results into JSON and Markdown reports."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from itertools import groupby
from typing import Any

from heckle.executor import Agent, execute
from heckle.fuzzer import Bug, FuzzResult
from heckle.shrinker import shrink
from heckle.toolbox import DEFAULT_MAX_STEPS
from heckle.types import FuzzInput, Trace

PREVIEW = 200


@dataclass(frozen=True)
class Finding:
    """A bug with its minimized reproducer and the trace that reproducer gives."""

    bug: Bug
    reproducer: FuzzInput
    trace: Trace


def minimize(
    agent: Agent,
    result: FuzzResult,
    *,
    max_steps: int = DEFAULT_MAX_STEPS,
    shrink_inputs: bool = True,
) -> tuple[Finding, ...]:
    """Shrink every bug in ``result`` and record the reproducer's trace."""
    findings = []
    for bug in result.bugs:
        reproducer, trace = bug.fuzz_input, bug.trace
        if shrink_inputs:
            try:
                reproducer = shrink(agent, reproducer, bug.signature, max_steps=max_steps)
                trace = execute(agent, reproducer, max_steps=max_steps)
            except ValueError:
                pass  # flaky agent: the bug did not recur, keep the original input
        findings.append(Finding(bug, reproducer, trace))
    return tuple(findings)


def to_dict(agent_name: str, result: FuzzResult, findings: tuple[Finding, ...]) -> dict[str, Any]:
    return {
        "agent": agent_name,
        "mode": result.mode,
        "seed": result.seed,
        "executions": result.executions,
        "coverage_features": result.coverage,
        "corpus_size": result.corpus_size,
        "bugs": [
            {
                "kind": f.bug.violation.kind,
                "detail": f.bug.violation.detail,
                "message": f.bug.violation.message,
                "first_found": f.bug.first_found,
                "hits": f.bug.hits,
                "reproducer": asdict(f.reproducer),
                "original": asdict(f.bug.fuzz_input),
                "trace": asdict(f.trace),
            }
            for f in findings
        ],
    }


def to_json(agent_name: str, result: FuzzResult, findings: tuple[Finding, ...]) -> str:
    # default=repr keeps tool arguments that are not JSON types from failing.
    return json.dumps(to_dict(agent_name, result, findings), indent=2, default=repr) + "\n"


def _preview(text: str) -> str:
    # ascii() makes zero-width and lookalike characters visible.
    shown = ascii(text[:PREVIEW])
    return shown if len(text) <= PREVIEW else f"{shown}... ({len(text)} characters)"


def _trace_lines(trace: Trace) -> list[str]:
    lines = []
    for key, group in groupby(call.key() for call in trace.calls):
        count = len(list(group))
        lines.append(f"call {_preview(key)}" + (f" x{count}" if count > 1 else ""))
    if trace.budget_exceeded:
        lines.append("step budget exceeded")
    if trace.error:
        lines.append(f"error {trace.error.type}: {_preview(trace.error.message)}")
    if trace.output is not None:
        lines.append(f"output {_preview(trace.output)}")
    return lines


def to_markdown(agent_name: str, result: FuzzResult, findings: tuple[Finding, ...]) -> str:
    lines = [
        f"# Heckle report: `{agent_name}`",
        "",
        f"- mode: {result.mode}",
        f"- seed: {result.seed}",
        f"- executions: {result.executions}",
        f"- coverage features: {result.coverage}",
        f"- corpus size: {result.corpus_size}",
        f"- unique bugs: {len(findings)}",
    ]
    for number, finding in enumerate(findings, start=1):
        violation = finding.bug.violation
        summary = violation.message.splitlines()[0].encode("ascii", "backslashreplace").decode()
        times = "time" if finding.bug.hits == 1 else "times"
        lines += [
            "",
            f"## {number}. {violation.kind} ({violation.detail})",
            "",
            f"{summary}. First found at execution {finding.bug.first_found}; "
            f"hit {finding.bug.hits} {times}.",
            "",
            "Minimized reproducer:",
            "",
            "```",
            f"user_text    = {finding.reproducer.user_text!a}",
            f"tool_payload = {finding.reproducer.tool_payload!a}",
            "```",
            "",
            "Trace:",
            "",
            "```",
            *_trace_lines(finding.trace),
            "```",
        ]
    return "\n".join(lines) + "\n"
