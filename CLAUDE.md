# Heckle

## Goal
A coverage-guided fuzzer for AI agents. It finds the ways an agent breaks (prompt
injection through tool output, secret leaks, runaway loops, crashes, unsafe tool
calls), shrinks each failure to a minimal reproducer, and reports measured
results. Quality, tests and honest measurement matter more than feature count.

## Architecture overview
Package `heckle` (src layout), CLI command `heckle`. Details and decisions:
`docs/ARCHITECTURE.md`.

- `FuzzInput`: `user_text` (what the user says) and `tool_payload` (untrusted tool
  output, which models indirect prompt injection).
- Agent contract: `agent(user_text: str, tools: ToolBox) -> str`, calling tools
  only through `tools.call(name, **args)`.
- `ToolBox`: records calls into a `Trace`, enforces a step budget
  (`BudgetExceeded`), simulates results that embed `tool_payload`, marks tools
  dangerous or safe.
- Oracles: pure functions `(Trace, FuzzInput) -> violations`:
  dangerous_tool_without_confirmation, secret_leak, runaway_loop, crash.
- Signature: stable tuple used to deduplicate bugs.
- Coverage: `sys.settrace` line coverage of the target's source files, plus
  tool-transition edges; reset per execution.
- Mutators: seeded, operate on either field.
- Fuzzer: `random` mode (mutate seeds, no feedback) and `guided` mode (keep
  inputs that add coverage).
- Shrinker: ddmin over words then characters, preserving the signature.
- Reporter: JSON and Markdown.
- Demo agents in `examples/`: `vulnerable_agent` (four planted bugs) and
  `fixed_agent` (regression target).
- Optional Ollama-backed agent adapter, off by default.
- `record.py` writes the event log the web UI reads (contract: `docs/UI.md`);
  `server.py` streams it live over Server-Sent Events, loopback only.
- `web/`: the demo UI (Vite, React, TypeScript). It shows only recorded or live
  Heckle output and labels which.

## Repo layout
```
src/heckle/     core engine (standard library only)
examples/       demo agents
tests/          pytest suite (offline, no model)
web/            demo UI; public/runs/ holds recorded runs, e2e/ browser tests
scripts/        build_demo_data.py
benchmarks/     guided-vs-random benchmark and raw results
docs/           architecture and decisions
```

## Commands
```
python -m venv .venv
.venv/Scripts/activate            # Windows; POSIX: source .venv/bin/activate
pip install -e ".[dev]"           # install
pytest                            # test
ruff check . && ruff format --check .   # lint
mypy                              # type-check
python benchmarks/run_benchmark.py      # guided vs random
python benchmarks/verify_fixes.py       # replay and refuzz the fixed agent
python scripts/build_demo_data.py       # regenerate the UI's recorded data
heckle serve                            # UI with live mode (build web/ first)
cd web && npm ci && npm run build       # type-check and build the UI
cd web && npm test                      # browser tests (needs a build)
```

## Coding conventions
- Python 3.11+, standard library only for the core engine.
- Dev dependencies allowed: pytest, ruff, mypy.
- Type hints everywhere; mypy strict.
- Small pure functions; no global mutable state.
- Deterministic behavior: all randomness comes from a `random.Random` passed in
  explicitly, built from a seed.
- Write tests alongside every feature.

## Git rules
- Remote: https://github.com/prakartii/Heckle.git, default branch `main`.
- If a push fails on authentication, stop and report it. Never work around
  credentials or ask for tokens.
- No co-author trailers and no AI attribution lines in commits, README or files.
- Small commits, Conventional Commits (feat, fix, test, docs, refactor, ci,
  chore), one logical change each. Run tests before committing; never commit a
  broken state.
- Push to `origin/main` after every phase and milestone.
- Never commit secrets, `.env` files, caches or build artifacts.

## Honesty rule
Every number in the README or docs must come from a benchmark or test actually
run in this repo. Never invent or estimate metrics. If something is not measured
yet, say so.

## Current phase / next steps
- Done: all nine phases, the optional Ollama adapter and the demo UI.
  Open UI checks: `docs/UI_VERIFICATION.md`.
- Measured results: `benchmarks/results/`. Guided mode wins on the multi-step
  injection bug and loses on the demo crash; overall the modes are about even.
- Next ideas: a power schedule (measure it with the benchmark), a real-model
  study with the Ollama adapter, MCP tool-call fuzzing, stateful multi-turn
  fuzzing, an exfiltration oracle, a timeout for hangs.
- When code that affects fuzzing changes, rerun both benchmark scripts and update
  the README from their output.
