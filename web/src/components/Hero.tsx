import { bugsOf, reached, snapshot, titleOf } from "../lib/run";
import { usePlayer } from "../lib/player";
import type { Run } from "../types";
import { Chart } from "./Chart";
import { safeText } from "./common";
import { PlayIcon } from "./icons";
import { SeverityBadge } from "./RunView";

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
          <dt>Inputs tried</dt>
          <dd>{state.cursor.toLocaleString("en-US")}</dd>
        </div>
        <div>
          <dt>Problems found</dt>
          <dd>
            {state.bugs.length} <span className="quiet">of {total}</span>
          </dd>
        </div>
        <div>
          <dt>Code reached</dt>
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

export function Hero({ run, onPlay, onUse }: { run: Run; onPlay: () => void; onUse: () => void }) {
  return (
    <section className="hero" aria-labelledby="hero-title">
      <div className="hero-copy">
        <h1 id="hero-title">Find where your agent breaks.</h1>
        <p>
          Heckle tests AI agents by trying thousands of odd and hostile inputs. When an agent does
          something it should not, such as deleting a file nobody asked it to, Heckle shows you the
          shortest input that causes it.
        </p>
        <div className="actions">
          <button type="button" className="button primary" onClick={onPlay} data-testid="hero-play">
            <PlayIcon />
            Watch a test run
          </button>
          <button type="button" className="button" onClick={onUse}>
            Test your own agent
          </button>
        </div>
        <p className="hero-note">
          This page shows saved results from a small demo agent with four bugs put there on purpose.
          There is nothing to install or sign up for to look around.
        </p>
      </div>
      <Miniature run={run} />
    </section>
  );
}
