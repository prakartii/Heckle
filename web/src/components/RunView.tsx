import { meaningOf, severityOf, titleOf, type Snapshot } from "../lib/run";
import type { BugEvent } from "../types";
import { Chart, type Series } from "./Chart";
import { Panel, safeText, type Source } from "./common";

export function Metrics({ state, source }: { state: Snapshot; source: Source }) {
  const tiles = [
    { id: "executions", label: "Inputs tried", value: state.cursor, hint: "Each one is a single run of the agent." },
    { id: "unique", label: "Problems found", value: state.bugs.length, hint: "Repeats of the same problem count once." },
    { id: "coverage", label: "Code reached", value: state.coverage, hint: "Lines and tool-to-tool steps seen so far." },
    { id: "corpus", label: "Inputs saved", value: state.corpus, hint: "Starting points for making new inputs." },
  ];
  return (
    <dl className="metrics">
      {tiles.map((tile) => (
        <div key={tile.id}>
          <dt>{tile.label}</dt>
          <dd data-testid={`metric-${tile.id}`}>{tile.value.toLocaleString("en-US")}</dd>
          <dd className="metric-note">{tile.hint}</dd>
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
      <span>{meaningOf(bug.kind)}</span>
      <code>{safeText(`${bug.kind}:${bug.detail}`)}</code>
      <span className="quiet">First seen on input number {bug.i}. Select to see why.</span>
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
        <Panel title="How much code was reached" source={source}>
          <Chart series={props.series} execs={props.execs} bugs={state.bugs} onBug={props.onSelect} />
        </Panel>
        <Panel
          title="Problems found"
          source={source}
          actions={<span className="quiet">Severity is this page’s ranking</span>}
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
                  ? `No problems in ${props.execs.toLocaleString("en-US")} inputs.`
                  : "No problems found yet."}
              </p>
            )}
          </div>
        </Panel>
      </div>
    </>
  );
}
