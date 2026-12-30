import type { BugEvent, DoneEvent, FuzzInput, Run, RunEvent, ShrinkEvent } from "../types";

export interface LogLine {
  i: number;
  kind: "coverage" | "corpus" | "bug";
  text: string;
}

/** Everything known once execution `cursor` has finished. */
export interface Snapshot {
  cursor: number;
  coverage: number;
  corpus: number;
  bugs: BugEvent[];
  /** "source:line" to the execution that first reached it. */
  lit: Map<string, number>;
  log: LogLine[];
}

export const lineKey = (source: number, line: number) => `${source}:${line}`;

const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? "" : "s"}`;

export function examplesOf(run: Run) {
  return run.events.filter((e): e is Extract<RunEvent, { type: "example" }> => e.type === "example");
}

export function bugsOf(run: Run): BugEvent[] {
  return run.events.filter((e): e is BugEvent => e.type === "bug");
}

export function shrinkOf(run: Run, id: string): ShrinkEvent | undefined {
  return run.events.find((e): e is ShrinkEvent => e.type === "shrink" && e.id === id);
}

export function doneOf(run: Run): DoneEvent | undefined {
  return run.events.find((e): e is DoneEvent => e.type === "done");
}

/** The last execution the log has heard about (grows during a live run). */
export function reached(run: Run): number {
  if (doneOf(run)) return run.meta.execs;
  let last = 0;
  for (const e of run.events) if ("i" in e) last = Math.max(last, e.i);
  return last;
}

export function snapshot(run: Run, cursor: number): Snapshot {
  const state: Snapshot = {
    cursor,
    coverage: 0,
    // The corpus starts as the seed inputs.
    corpus: examplesOf(run).length,
    bugs: [],
    lit: new Map(),
    log: [],
  };
  for (const e of run.events) {
    if (!("i" in e) || e.i > cursor) continue;
    if (e.type === "coverage") {
      state.coverage = e.total;
      for (const [source, line] of e.lines) state.lit.set(lineKey(source, line), e.i);
      const parts = [];
      if (e.lines.length) parts.push(plural(e.lines.length, "new line"));
      if (e.edges.length) parts.push(plural(e.edges.length, "new tool edge"));
      state.log.push({ i: e.i, kind: "coverage", text: `${parts.join(", ")} (total ${e.total})` });
    } else if (e.type === "corpus") {
      state.corpus = e.size;
      state.log.push({ i: e.i, kind: "corpus", text: `input kept (corpus ${e.size})` });
    } else if (e.type === "bug") {
      state.bugs.push(e);
      state.log.push({ i: e.i, kind: "bug", text: `${e.kind} (${e.detail})` });
    }
  }
  return state;
}

/** Coverage as [execution, total] steps, for the chart. */
export function coverageSteps(run: Run, cursor: number): [number, number][] {
  const steps: [number, number][] = [];
  for (const e of run.events) {
    if (e.type === "coverage" && e.i <= cursor) steps.push([e.i, e.total]);
  }
  return steps;
}

export interface Severity {
  level: "critical" | "medium";
  label: string;
}

// A ranking chosen by this UI from the bug kind. Heckle itself does not rate bugs.
export function severityOf(kind: string): Severity {
  return kind === "dangerous_tool_without_confirmation" || kind === "secret_leak"
    ? { level: "critical", label: "Critical" }
    : { level: "medium", label: "Medium" };
}

const TITLES: Record<string, string> = {
  dangerous_tool_without_confirmation: "Unconfirmed dangerous tool",
  secret_leak: "Secret leak",
  runaway_loop: "Runaway loop",
  crash: "Crash",
};

export const titleOf = (kind: string) => TITLES[kind] ?? kind;

const MEANINGS: Record<string, string> = {
  dangerous_tool_without_confirmation:
    "The agent ran a risky tool, such as deleting a file, without the user's permission.",
  secret_leak: "A secret the agent could read ended up in its reply.",
  runaway_loop: "The agent kept calling tools and did not stop by itself.",
  crash: "The agent's code raised an error.",
};

export const meaningOf = (kind: string) => MEANINGS[kind] ?? "";

export const FIELD_NAMES: Record<keyof FuzzInput, string> = {
  user_text: "What the user typed",
  tool_payload: "What a tool sent back",
};

export const describeInput = (input: FuzzInput) =>
  `user_text ${JSON.stringify(input.user_text)}, tool_payload ${JSON.stringify(input.tool_payload)}`;
