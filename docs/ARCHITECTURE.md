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
