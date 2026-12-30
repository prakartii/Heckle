import { titleOf } from "../lib/run";
import type { Benchmark, Comparison, Mode } from "../types";
import { Panel } from "./common";

const MODES: Mode[] = ["guided", "random"];
const nameOf = (id: string) => {
  const [kind, detail] = id.split(":");
  return detail ? `${titleOf(kind)} (${detail})` : "First bug";
};
const formatP = (p: number) => (p < 0.001 ? "< 0.001" : String(p));

function Bars(props: { rows: Comparison[]; total: number }) {
  return (
    <div className="bars">
      {props.rows.map((row) => (
        <div key={row.name} className="bar-group">
          <span>{nameOf(row.name)}</span>
          {MODES.map((mode) => (
            <div key={mode} className="bar-row">
              <span className="quiet">{mode}</span>
              <span className="bar-track">
                <span className={`bar ${mode}`} style={{ transform: `scaleX(${row[mode].found / props.total})` }} />
              </span>
              <b>
                {row[mode].found}/{props.total}
              </b>
            </div>
          ))}
        </div>
      ))}
    </div>
  );
}

export function Compare({ data }: { data: Benchmark }) {
  const { meta, modes, firstBug, bugs } = data;
  const wins = bugs.filter((b) => b.p < 0.05 && b.guided.found > b.random.found);
  const losses = bugs.filter((b) => b.p < 0.05 && b.guided.found < b.random.found);
  const share = (x: number) => `${Math.round(x * 100)}%`;

  return (
    <>
      <p className="takeaway">
        Short answer: neither way wins overall on this demo agent.
      </p>
      <p className="detail">
        “Guided” saves inputs that reach new code and builds on them. “Random” does not. Guided found {modes.guided.bugsMean} bugs
        per run against {modes.random.bugsMean} for random, and its median first bug came at
        input {firstBug.guided.median} against {firstBug.random.median} (sign test p ={" "}
        {firstBug.p}).
        {wins.map((b) => (
          <span key={b.name}>
            {" "}
            It is much better at {nameOf(b.name).toLowerCase()}: found in {b.guided.found} of{" "}
            {meta.seeds} runs against {b.random.found}.
          </span>
        ))}
        {losses.map((b) => (
          <span key={b.name}>
            {" "}
            It is worse at {nameOf(b.name).toLowerCase()}: {b.guided.found} against{" "}
            {b.random.found}. Only {share(modes.guided.crashReady)} of its final parent pool still
            reached the crashing line, against {share(modes.random.crashReady)} for random.
          </span>
        ))}
      </p>
      <div className="compare-grid">
        <Panel title="Runs that found each bug" source="benchmark">
          <Bars rows={bugs} total={meta.seeds} />
        </Panel>
        <Panel title="How soon each bug was found" source="benchmark">
          <div className="table-wrap" tabIndex={0} role="region" aria-label="Benchmark table" data-lenis-prevent>
            <table>
              <thead>
                <tr>
                  <th scope="col">Measure</th>
                  <th scope="col">Guided, typical input number</th>
                  <th scope="col">Random, typical input number</th>
                  <th scope="col">Guided wins</th>
                  <th scope="col">Random wins</th>
                  <th scope="col">p-value</th>
                </tr>
              </thead>
              <tbody>
                {[firstBug, ...bugs].map((row) => (
                  <tr key={row.name}>
                    <th scope="row">{nameOf(row.name)}</th>
                    <td>{row.guided.median}</td>
                    <td>{row.random.median}</td>
                    <td>{row.guidedWins}</td>
                    <td>{row.randomWins}</td>
                    <td>{formatP(row.p)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="note">
            Lower input numbers are better. A p-value under 0.05 suggests the difference is not chance.
            {" "}{meta.seeds} repeat runs per way, {meta.execs.toLocaleString("en-US")} inputs each, at
            commit <code>{meta.commit}</code> with Python {meta.python}. A run that missed a bug
            counts as above the budget in the median. Wins compare the two modes seed by seed. One
            small target, written by the same author as the fuzzer.
          </p>
        </Panel>
      </div>
    </>
  );
}
