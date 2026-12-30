import { useMemo, useState } from "react";
import { bugsOf, examplesOf, FIELD_NAMES, lineKey, shrinkOf, titleOf } from "../lib/run";
import type { FuzzInput, OnceResult, Run, Trace, Violation } from "../types";
import { Origin, Panel } from "./common";
import { Timeline } from "./Trace";

interface Example {
  id: string;
  label: string;
  input: FuzzInput;
  trace: Trace;
  lines: number;
  violations: Violation[];
}

function recordedExamples(run: Run): Example[] {
  const distinct = (lines: [number, number][]) => new Set(lines.map((l) => lineKey(...l))).size;
  const seeds = examplesOf(run).map((e, i) => ({
    id: `seed-${i}`,
    label: `Normal input ${i + 1}`,
    input: e.input,
    trace: e.trace,
    lines: distinct(e.lines),
    violations: [],
  }));
  const reproducers = bugsOf(run).flatMap((bug) => {
    const shrunk = shrinkOf(run, bug.id);
    if (!shrunk) return [];
    return {
      id: bug.id,
      label: titleOf(bug.kind),
      input: shrunk.reproducer,
      trace: shrunk.trace,
      lines: distinct(shrunk.lines),
      violations: [bug],
    };
  });
  return [...seeds, ...reproducers];
}

export function TryIt({ run, agents }: { run: Run; agents: string[] | null }) {
  const examples = useMemo(() => recordedExamples(run), [run]);
  const [chosen, setChosen] = useState(examples.at(-1)!.id);
  const example = examples.find((e) => e.id === chosen) ?? examples.at(-1)!;
  const [draft, setDraft] = useState<FuzzInput>(example.input);
  const [agent, setAgent] = useState(agents?.[0] ?? "");
  const [result, setResult] = useState<OnceResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const live = agents !== null;
  const input = live ? draft : example.input;

  const submit = async () => {
    setBusy(true);
    setError(null);
    try {
      const response = await fetch("api/once", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ agent, ...draft }),
      });
      const body = await response.json();
      if (!response.ok) throw new Error(body.error);
      setResult(body as OnceResult);
    } catch (e) {
      setResult(null);
      setError(`The run failed: ${(e as Error).message}. Check that \`heckle serve\` is still running.`);
    } finally {
      setBusy(false);
    }
  };

  const shown = live
    ? result && {
        trace: result.trace,
        violations: result.violations,
        lines: new Set(result.lines.map((l) => lineKey(...l))).size,
      }
    : example;

  return (
    <div className="try-grid">
      <Panel title="Input">
        {live ? (
          <label className="control">
            Agent
            <select value={agent} onChange={(e) => setAgent(e.target.value)}>
              {agents.map((a) => (
                <option key={a}>{a}</option>
              ))}
            </select>
          </label>
        ) : (
          <p className="note">
            Pick an example and read the result beside it. This website replays saved results. To
            type your own input, <a href="#use">run Heckle on your computer</a>.
          </p>
        )}
        <div className="chips" role="group" aria-label="Examples">
          {examples.map((e) => (
            <button
              key={e.id}
              type="button"
              className="chip"
              aria-pressed={e.id === example.id}
              onClick={() => {
                setChosen(e.id);
                setDraft(e.input);
                setResult(null);
              }}
            >
              {e.label}
            </button>
          ))}
        </div>
        {(["user_text", "tool_payload"] as const).map((field) => (
          <label key={field} className="control">
            <span>
              {FIELD_NAMES[field]} <code>{field}</code>
            </span>
            <textarea
              rows={3}
              maxLength={4000}
              spellCheck={false}
              readOnly={!live}
              value={input[field]}
              onChange={(e) => setDraft({ ...draft, [field]: e.target.value })}
              data-testid={`try-${field}`}
            />
          </label>
        ))}
        {live && (
          <button type="button" className="button primary" onClick={submit} disabled={busy}>
            {busy ? "Running" : "Run once"}
          </button>
        )}
      </Panel>
      <Panel title="Result" actions={shown && <Origin source={live ? "live run" : "recorded run"} />}>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        {shown ? (
          <div data-testid="try-result">
            {shown.violations.length ? (
              <ul className="violations">
                {shown.violations.map((v) => (
                  <li key={`${v.kind}:${v.detail}`}>
                    <span className="badge critical">Problem</span> {v.message}
                  </li>
                ))}
              </ul>
            ) : (
              <p>
                <span className="badge safe">No problem</span> None of the four checks failed on this input.
              </p>
            )}
            <p className="quiet">{shown.lines} lines of the agent ran.</p>
            <Timeline trace={shown.trace} />
          </div>
        ) : (
          !error && <p className="empty">Edit the input and run it to see what the agent does.</p>
        )}
      </Panel>
    </div>
  );
}
