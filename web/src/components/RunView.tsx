import { severityOf, titleOf, type Snapshot } from "../lib/run";
import type { BugEvent } from "../types";
import { Chart, type Series } from "./Chart";
import { Panel, safeText, type Source } from "./common";

export function Metrics({ state, source }: { state: Snapshot; source: Source }) {
  const tiles = [
    { label: "Executions", value: state.cursor },
    { label: "Unique bugs", value: state.bugs.length },
    { label: "Coverage features", value: state.coverage, hint: "lines plus tool edges" },
    { label: "Corpus inputs", value: state.corpus, hint: "parents available to mutate" },
  ];
  return (
    <dl className="metrics">
      {tiles.map((tile) => (
        <div key={tile.label} title={tile.hint}>
          <dt>{tile.label}</dt>
          <dd data-testid={`metric-${tile.label.split(" ")[0].toLowerCase()}`}>
            {tile.value.toLocaleString("en-US")}
          </dd>
          <dd className="metric-source">{source}</dd>
        </div>
      ))}
    </dl>
  );
}

export function SeverityBadge({ kind }: { kind: string }) {
  const severity = severityOf(kind);
  return <span className={`badge ${severity.level}`}>{severity.label}</span>;
}

export function BugCard(props: { bug: BugEvent; selected: boolean; onSelect: () => void }) {
  const { bug } = props;
  return (
    <button type="button" className="bug-card" aria-pressed={props.selected} onClick={props.onSelect}>
      <span className="bug-title">
        <strong>{titleOf(bug.kind)}</strong>
        <SeverityBadge kind={bug.kind} />
      </span>
      <code>{safeText(`${bug.kind}:${bug.detail}`)}</code>
      <span className="quiet">First found at execution {bug.i}</span>
    </button>
  );
}

export function RunView(props: {
  series: Series[];
  execs: number;
  state: Snapshot;
  source: Source;
  running: boolean;
  selected: string | null;
  onSelect: (id: string) => void;
}) {
  const { state, source } = props;
  const finished = state.cursor >= props.execs && !props.running;
  return (
    <>
      <Metrics state={state} source={source} />
      <div className="run-grid">
        <Panel title="Coverage over executions" source={source}>
          <Chart series={props.series} execs={props.execs} bugs={state.bugs} onBug={props.onSelect} />
        </Panel>
        <Panel
          title="Bugs"
          source={source}
          actions={<span className="quiet" title="Assigned by this UI from the bug kind">severity by kind</span>}
        >
          <div className="bug-feed" aria-live="polite">
            {state.bugs.map((bug) => (
              <BugCard
                key={bug.id}
                bug={bug}
                selected={props.selected === bug.id}
                onSelect={() => props.onSelect(bug.id)}
              />
            ))}
            {state.bugs.length === 0 && (
              <p className="empty">
                {finished
                  ? `No bugs in ${props.execs.toLocaleString("en-US")} executions.`
                  : "No bugs found yet."}
              </p>
            )}
          </div>
        </Panel>
      </div>
    </>
  );
}
