# Architecture

## Data flow

```
 seeds --> corpus --> mutators --> FuzzInput(user_text, tool_payload)
             ^                          |
             |                          v
             |            +--------- executor ----------+
             |            |  agent(user_text, toolbox)  |
             |            |        |          ^         |
             |            |  tools.call(...)  | result embeds tool_payload
             |            |        v          |         |
             |            |          ToolBox            |
             |            +------|--------------|-------+
             |                   v              v
             |               coverage         Trace
             |                   |              |
             +---- new coverage -+           oracles
               (guided mode only)               |
                                                v
                               violations --> dedupe by signature
                                                |
                                                v
                                   shrinker (ddmin) --> reporter
```

## Components

### Core types
`FuzzInput` is an immutable pair of strings. `Trace` records one execution: tool
calls, final output, whether the step budget was exhausted, and any error.

### ToolBox
The only way an agent touches the outside world. It records every call, enforces
a step budget, and returns simulated results that embed the fuzz input's
`tool_payload`. Each tool is marked safe or dangerous. A new ToolBox is built for
every execution.

### Oracles
Pure functions over `(FuzzInput, Trace)`. Each returns zero or more violations,
and each violation carries a signature such as `("crash", "ValueError")`.

### Coverage
Lines executed in the target's source files (via `sys.settrace`) plus edges
between consecutive tool calls.

### Fuzz loop
Executes seeds, then repeatedly picks a parent, applies a few mutations and runs
the result. In `random` mode parents are always seeds. In `guided` mode an input
that adds coverage joins the corpus and can be a parent.

### Shrinker and reporter
The shrinker minimizes each field while the same signature still reproduces. The
reporter writes JSON and Markdown grouped by signature.

## Decisions
Design choices made where the brief was open. Each picks the simplest option.

- Agents are plain callables; there is no agent base class.
- The core engine imports only the standard library.
- `BudgetExceeded` derives from `BaseException`, so an agent's
  `except Exception` cannot swallow it. The ToolBox also sets a flag, so the
  overrun is visible even if the agent catches it explicitly.
- The budget only counts tool calls. A pure-Python infinite loop that never
  calls a tool is not detected; this is a known limitation.
- `read_file` embeds the secret marker only for `.env` and `secrets.txt`.
- A call to an unknown tool is recorded and raises `UnknownToolError`.
- Simulated results never echo call arguments, so only `tool_payload` (and the
  planted secret) can reach the agent through a tool. User text cannot
  masquerade as tool output.
- Both modes apply the same mutation stacking and use the same seeds; the only
  difference is whether inputs that add coverage can become parents.
- Coverage is collected in both modes (so it can be reported), but `random`
  mode never acts on it.
- The seeds are executed first and count toward the execution budget.
- Tool edges include one from a `<start>` marker to the first tool.
- Exit status: 0 no bugs, 1 bugs found, 2 usage or setup error.
- Reports contain no timestamps or durations, so equal runs give equal reports.
- Markdown reports print inputs with `ascii()` so invisible and lookalike
  characters show.
- `HarnessError` (bad agent spec, unreachable model server) derives from
  `BaseException`, so it is never recorded as an agent crash.

## Ollama adapter (optional)

`heckle.adapters.ollama:agent` is a tool-calling loop over Ollama's `/api/chat`,
written with the standard library. The core engine never imports it, and its
tests use a scripted transport, so they need no model.

- At most 8 model turns per execution.
- `temperature` 0 and a fixed `seed` reduce variation, but a real model is not
  guaranteed to be deterministic.
- The dangerous-tool oracle flags any dangerous call without the confirmation
  token, including one the user plainly asked for. For a real model, read the
  reproducer to tell that apart from prompt injection.
- Coverage is collected from the adapter's own file, so feedback comes mostly
  from tool-transition edges.

## Further decisions

- The shrinker uses the complement-only form of ddmin: it tries removing chunks,
  never keeping one chunk alone. The result is still 1-minimal (no single word or
  character can be removed) and the code is shorter.
- An agent that returns a non-string or raises `SystemExit` counts as a crash.
- Parent selection is uniform. The benchmark shows the cost of this on the demo
  crash; a power schedule is on the roadmap.

## Benchmarks

`benchmarks/run_benchmark.py` compares the two modes and
`benchmarks/verify_fixes.py` checks the fixed agent. Results are committed under
`benchmarks/results/`. A test keeps the README's tables equal to the results file.
Results depend on the Python version in principle, since line events feed
coverage; the committed ones record the version used.

## Recording and serving

`record.py` turns one run into an event list by observing the fuzzer and the
shrinker through optional callbacks; neither changes behavior when observed.
`server.py` streams the same events over SSE. It is standard library only,
listens on 127.0.0.1, runs only agents named at start-up, rejects non-local
`Host` and `Origin` headers, and allows two runs at a time. The event schema is
in [UI.md](UI.md).
