import { useEffect, useMemo, useRef } from "react";
import { highlight } from "../lib/highlight";
import { lineKey, type Snapshot } from "../lib/run";
import type { Run } from "../types";
import { Panel, type Source } from "./common";

const LOG_LIMIT = 200;
const KINDS = { coverage: "new code", corpus: "saved", bug: "problem" };

export function CodeCard({ run, state, source }: { run: Run; state: Snapshot; source: Source }) {
  const file = run.meta.sources[0];
  const code = useMemo(() => highlight(file.lines), [file]);
  const executable = useMemo(() => new Set(file.executable), [file]);
  const terminal = useRef<HTMLDivElement>(null);
  const lit = file.executable.filter((n) => state.lit.has(lineKey(0, n))).length;

  useEffect(() => {
    const node = terminal.current;
    if (node) node.scrollTop = node.scrollHeight;
  }, [state.log.length]);

  return (
    <Panel
      className="code-card"
      title={<code>{file.file}</code>}
      source={source}
      actions={
        <span className="quiet">
          {lit} of {file.executable.length} function lines run so far
        </span>
      }
    >
      <div className="code" tabIndex={0} aria-label={`Source of ${file.file}`} data-lenis-prevent>
        <ol>
          {code.map((tokens, index) => {
            const number = index + 1;
            const at = state.lit.get(lineKey(0, number));
            const status = at !== undefined ? "lit" : executable.has(number) ? "unlit" : "";
            return (
              <li
                key={number}
                className={status}
                title={at !== undefined ? `First reached at execution ${at}` : undefined}
              >
                <code>{tokens}</code>
              </li>
            );
          })}
        </ol>
      </div>
      <div
        className="terminal"
        ref={terminal}
        tabIndex={0}
        role="log"
        aria-label="Fuzzer events"
        aria-live="off"
        data-lenis-prevent
      >
        <p>
          $ heckle run {run.meta.agent} --execs {run.meta.execs} --seed {run.meta.seed} --mode{" "}
          {run.meta.mode}
        </p>
        {state.log.slice(-LOG_LIMIT).map((entry, i) => (
          <p key={`${entry.i}-${entry.kind}-${i}`} className={`log-${entry.kind}`}>
            <span className="log-at">{entry.i}</span>
            <span className="log-kind">{KINDS[entry.kind]}</span>
            <span>{entry.text}</span>
          </p>
        ))}
        {state.log.length === 0 && <p className="quiet">No events yet.</p>}
      </div>
    </Panel>
  );
}
