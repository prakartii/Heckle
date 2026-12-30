# Demo UI

The UI shows real Heckle output only: recorded runs (static replay) or a live run
from `heckle serve`. Every figure on screen is labelled "recorded run",
"live run" or "benchmark".

## Layout

```
web/                  Vite + React + TypeScript app
web/public/runs/      recorded runs written by `heckle record`
web/public/data/      benchmark summary exported from benchmarks/results/
src/heckle/record.py  event log
src/heckle/server.py  `heckle serve` (standard library only)
```

## Data contract (schema 1)

A recorded run is one JSON object. A live stream sends the same data, one object
per Server-Sent Event message: first `{"type": "meta", "meta": Meta}`, then the
same events, or `{"type": "error", "message"}`. The UI has one reducer.

```
{ "meta": Meta, "events": Event[] }
```

`Meta`: `schema`, `agent`, `mode`, `seed`, `execs`, `maxSteps`, `heckle`,
`python`, `sources: [{file, lines[], executable[]}]`. File names are bare names,
never local paths.

| event `type` | fields | when |
|---|---|---|
| `example` | `input`, `trace`, `lines` | first: one per seed input |
| `coverage` | `i`, `lines: [[source, line]]`, `edges: [[from, to]]`, `total` | execution `i` reached something new |
| `corpus` | `i`, `input`, `size` | guided mode kept execution `i` |
| `bug` | `i`, `id`, `kind`, `detail`, `message`, `input`, `trace` | first time a signature appears |
| `progress` | `i`, `coverage`, `corpus`, `bugs` | every 250 executions |
| `shrink` | `id`, `steps: [{field, unit, text}]`, `reproducer`, `trace`, `lines` | after fuzzing, one per bug |
| `done` | `executions`, `coverage`, `corpus`, `hits: {id: n}` | last |

`input` is `{user_text, tool_payload}`. `trace` is
`{calls: [{name, args, dangerous}], output, budget_exceeded, error}`.
A shrink `step` is one accepted reduction: the full text of `field` afterwards.
The UI derives what was struck out by comparing it with the previous text.

`scripts/build_demo_data.py` writes the three recorded runs (seed 1, 5000
executions) and `web/public/data/benchmark.json`; a test checks that they match
what the code produces. Recorded files contain no timestamps or durations, so the same configuration and
Python version give the same file.

## Live server

`heckle serve` binds to 127.0.0.1. It runs only the demo agents and agents named
with `--agent` at start-up: a web page can never make it import a module. It
rejects requests whose `Host` or `Origin` is not local, and caps the execution
budget and input length.

| endpoint | purpose |
|---|---|
| `GET /api/agents` | allowed agents |
| `GET /api/fuzz?agent=&mode=&seed=&execs=` | SSE stream of a run |
| `POST /api/once` | run one `{agent, user_text, tool_payload}` |

## Design skills used

Cloned to `~/design-skills/` (outside this repository) on 2026-12-30. Only
Markdown guidance was copied into the gitignored `.claude/skills/`, plus the
data files and standard-library search script of ui-ux-pro-max. No skill
script, hook or installer was run except that search script.

| repository | commit | license | installed |
|---|---|---|---|
| nextlevelbuilder/ui-ux-pro-max-skill | c5bf3c9af749 | MIT | yes |
| Leonxlnx/taste-skill | 033b4aa63209 | MIT | text only; its `Stop` hook removed |
| pbakaus/impeccable | 98b3a9d307d5 | Apache-2.0 | text only; its launcher downloads a binary |
| Nutlope/hallmark | 04977e15f3df | MIT | text only; hook installer and image generator left out |
| erkamyaman/unslop-anything | aa2c6fc8b5fe | MIT | text only |
| superdesigndev/superdesign-skill | f9f05cd988c2 | MIT | **no**: needs `npx` CLI, a login and a remote service |
| emilkowalski/skills | 3ee2f065beba | MIT | `emil-design-eng`, `improve-animations` |
| greensock/gsap-skills | aed9cfd32777 | MIT | core, timeline, scrolltrigger, performance |
| cloudai-x/threejs-skills | 9dd1234d3a3b | MIT | fundamentals, performance |
| AThevon/genjutsu | 49f988cbb1a8 | MIT | `tells`, `motion-principles` |

## Licenses

| library | terms | used |
|---|---|---|
| GSAP (npm `gsap`) | GSAP Standard "no charge" license, not an OSI license. Free including commercial use and all plugins. Prohibited: using it in a no-code animation builder that competes with Webflow. Notices must stay. | yes, as an npm dependency |
| Lenis (npm `lenis`) | MIT | yes |
| React, React DOM, Vite | MIT | yes |
| Inter, JetBrains Mono (`@fontsource-variable/*`) | SIL OFL 1.1 | yes, self-hosted |
| React Bits | MIT with Commons Clause: may not be redistributed as components. Distributed as source to copy, not as an npm package. (The npm package named `react-bits` is an unrelated project.) | **no** |
| Vanta (npm `vanta`) | MIT; last published 2022 and built against an old Three.js | **no** |
| Three.js | MIT | **no** (see below) |
| Playwright, TypeScript (development only) | Apache-2.0 | yes |
| `@axe-core/playwright` (development only) | MPL-2.0 | yes, unmodified, tests only |
| `@types/node` (development only) | MIT | yes |

GSAP's license is the one restriction to remember if this code is reused.

## Design system decisions

Where the skills disagree, the brief wins, then accessibility, then the rule that
removes something.

| topic | decision | guided by |
|---|---|---|
| Typography | Inter for UI, JetBrains Mono only for code, inputs and measurements. Tabular numerals for figures. Display size capped at 4.5rem, body measure near 65ch. | brief; impeccable craft floor |
| Labels | No eyebrows, no tracked capitals, no `01/02` numbering, no middle-dot strings, no arrows glued to links. | hallmark floor, taste-skill, impeccable |
| Color | Every color is a token. One accent; red and amber are reserved for severity, always with a text label. Light by default. | hallmark floor; ui-ux-pro-max accessibility rules |
| Spacing | 4px base grid; tight groups, generous section gaps, more space above a heading than below. | impeccable |
| Motion | UI transitions under 300ms with strong ease-out; never `transition: all`; only transform and opacity, plus SVG stroke for chart drawing; no animation on keyboard-opened palette. One authored moment: coverage lighting up. | emil-design-eng, gsap-performance, motion-principles |
| Reduced motion | Smooth scrolling, reveals and playback tweening are off; final states show at once. | all of them |
| 3D and hero background | No Three.js or Vanta. The hero shows the product itself (a live miniature of the run view), which says more than a decorative field and costs no WebGL. | taste-skill ("one subject"), genjutsu tells (decorative filler) |
| Components | Own components. No component library. | React Bits decision above |
| Copy and data | No invented numbers, testimonials or logos. Errors name the problem and the next step. | hallmark, unslop-anything, repo honesty rule |

Not applied:

- ui-ux-pro-max's generated system (dark-only, green call to action, IBM Plex):
  the brief asks for light by default and Inter.
- hallmark's theme dealing, stamp comments and 80-words-per-screen limit, and
  taste-skill's eight-section minimum: built for marketing sites, not a tool.
- impeccable's "pick a direction" gate and engine, superdesign's canvas: need
  network services or binaries.
- cloudai-x Three.js guidance: nothing here is 3D.
