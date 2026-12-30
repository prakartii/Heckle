// The data contract, schema 1. See docs/UI.md.

export interface FuzzInput {
  user_text: string;
  tool_payload: string;
}

export interface ToolCall {
  name: string;
  args: Record<string, unknown>;
  dangerous: boolean;
}

export interface Trace {
  calls: ToolCall[];
  output: string | null;
  budget_exceeded: boolean;
  error: { type: string; message: string } | null;
}

export interface Source {
  file: string;
  lines: string[];
  executable: number[];
}

export type Mode = "guided" | "random";

export interface Meta {
  schema: number;
  agent: string;
  mode: Mode;
  seed: number;
  execs: number;
  maxSteps: number;
  heckle: string;
  python: string;
  sources: Source[];
}

/** [source index, line number] */
export type Line = [number, number];

export interface ShrinkStep {
  field: keyof FuzzInput;
  unit: "word" | "char";
  text: string;
}

export interface CoverageEvent {
  type: "coverage";
  i: number;
  lines: Line[];
  edges: [string, string][];
  total: number;
}

export interface BugEvent {
  type: "bug";
  i: number;
  id: string;
  kind: string;
  detail: string;
  message: string;
  input: FuzzInput;
  trace: Trace;
}

export interface ShrinkEvent {
  type: "shrink";
  id: string;
  steps: ShrinkStep[];
  reproducer: FuzzInput;
  trace: Trace;
  lines: Line[];
}

export interface DoneEvent {
  type: "done";
  executions: number;
  coverage: number;
  corpus: number;
  hits: Record<string, number>;
}

export type RunEvent =
  | { type: "example"; input: FuzzInput; trace: Trace; lines: Line[] }
  | CoverageEvent
  | { type: "corpus"; i: number; input: FuzzInput; size: number }
  | BugEvent
  | { type: "progress"; i: number; coverage: number; corpus: number; bugs: number }
  | ShrinkEvent
  | DoneEvent;

export interface Run {
  meta: Meta;
  events: RunEvent[];
}

export interface RunIndexEntry {
  id: string;
  label: string;
  file: string;
}

export interface Violation {
  kind: string;
  detail: string;
  message: string;
}

export interface OnceResult {
  meta: Meta;
  input: FuzzInput;
  trace: Trace;
  lines: Line[];
  violations: Violation[];
}

export interface Measure {
  found: number;
  median: string;
  mean: string;
  values: (number | null)[];
}

export interface Comparison {
  name: string;
  guided: Measure;
  random: Measure;
  guidedWins: number;
  randomWins: number;
  p: number;
}

export interface Benchmark {
  meta: { seeds: number; execs: number; commit: string; python: string; platform: string };
  modes: Record<
    Mode,
    { bugsMean: number; bugsMedian: number; complete: number; runs: number; crashReady: number }
  >;
  firstBug: Comparison;
  bugs: Comparison[];
}
