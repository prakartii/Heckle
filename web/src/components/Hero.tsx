import { bugsOf, reached, snapshot, titleOf } from "../lib/run";
import { usePlayer } from "../lib/player";
import type { Run } from "../types";
import { Chart } from "./Chart";
import { safeText } from "./common";
import { PlayIcon } from "./icons";
import { SeverityBadge } from "./RunView";
import { REPO } from "../lib/links";

/** A small, self-playing copy of the run view, fed by a recorded run. */
function Miniature({ run }: { run: Run }) {
  const player = usePlayer(reached(run));
  const state = snapshot(run, player.cursor);
  const total = bugsOf(run).length;
  return (
    <figure className="miniature">
      <figcaption>
        <code>{run.meta.agent}</code>
        <span className="origin">recorded run</span>
        <button type="button" className="button small ghost" onClick={player.play} disabled={player.playing}>
          <PlayIcon />
          Replay
        </button>
      </figcaption>
      <dl className="mini-metrics">
        <div>
          <dt>Executions</dt>
          <dd>{state.cursor.toLocaleString("en-US")}</dd>
        </div>
        <div>
          <dt>Unique bugs</dt>
          <dd>
            {state.bugs.length} <span className="quiet">of {total}</span>
          </dd>
        </div>
        <div>
          <dt>Coverage</dt>
          <dd>{state.coverage}</dd>
        </div>
      </dl>
      <Chart
        compact
        height={120}
        execs={run.meta.execs}
        bugs={state.bugs}
        series={[{ key: run.meta.mode, label: run.meta.mode, run, cursor: player.cursor, current: true }]}
      />
      <ul>
        {bugsOf(run).map((bug) => (
          <li key={bug.id} className={bug.i <= player.cursor ? "found" : ""}>
            <SeverityBadge kind={bug.kind} />
            <span>{titleOf(bug.kind)}</span>
            <code>{safeText(bug.detail)}</code>
            <span className="quiet">at {bug.i}</span>
          </li>
        ))}
      </ul>
    </figure>
  );
}

export function Hero({ run, onPlay }: { run: Run; onPlay: () => void }) {
  return (
    <section className="hero" aria-labelledby="hero-title">
      <div className="hero-copy">
        <h1 id="hero-title">Find where your agent breaks.</h1>
        <p>
          Heckle is a coverage-guided fuzzer for AI agents: it feeds them hostile input and tool
          output, then shrinks each failure to a minimal reproducer.
        </p>
        <div className="actions">
          <button type="button" className="button primary" onClick={onPlay} data-testid="hero-play">
            <PlayIcon />
            Play a recorded run
          </button>
          <a className="button" href={REPO}>
            View on GitHub
          </a>
        </div>
      </div>
      <Miniature run={run} />
    </section>
  );
}
