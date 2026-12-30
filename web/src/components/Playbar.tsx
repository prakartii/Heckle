import { useState } from "react";
import type { Live, LiveConfig } from "../lib/live";
import type { Player } from "../lib/player";
import type { Mode, RunIndexEntry } from "../types";
import { Segmented } from "./common";
import { PauseIcon, PlayIcon } from "./icons";

export type Origin = "recorded" | "live";

function LiveControls({ agents, maxExecs, live }: { agents: string[]; maxExecs: number; live: Live }) {
  const [config, setConfig] = useState<LiveConfig>({ agent: agents[0], mode: "guided", seed: 1, execs: 5000 });
  const valid =
    Number.isInteger(config.seed) && config.seed >= 0 &&
    Number.isInteger(config.execs) && config.execs >= 1 && config.execs <= maxExecs;
  return (
    <form
      className="live-controls"
      onSubmit={(e) => {
        e.preventDefault();
        if (live.running) live.stop();
        else if (valid) live.start(config);
      }}
    >
      <label className="control inline">
        Agent
        <select value={config.agent} onChange={(e) => setConfig({ ...config, agent: e.target.value })}>
          {agents.map((a) => (
            <option key={a}>{a}</option>
          ))}
        </select>
      </label>
      <label className="control inline">
        Mode
        <select value={config.mode} onChange={(e) => setConfig({ ...config, mode: e.target.value as Mode })}>
          <option>guided</option>
          <option>random</option>
        </select>
      </label>
      <label className="control inline">
        Seed
        <input
          type="number"
          min={0}
          value={config.seed}
          onChange={(e) => setConfig({ ...config, seed: e.target.valueAsNumber })}
        />
      </label>
      <label className="control inline">
        Executions
        <input
          type="number"
          min={1}
          max={maxExecs}
          value={config.execs}
          onChange={(e) => setConfig({ ...config, execs: e.target.valueAsNumber })}
        />
      </label>
      <button type="submit" className="button small primary" disabled={!live.running && !valid}>
        {live.running ? "Stop" : "Start run"}
      </button>
    </form>
  );
}

export function Playbar(props: {
  source: Origin;
  onSource: (source: Origin) => void;
  server: { agents: string[]; maxExecs: number } | null;
  live: Live;
  index: RunIndexEntry[];
  runId: string;
  onRun: (id: string) => void;
  player: Player;
  execs: number;
  playable: boolean;
}) {
  const { player, source, live } = props;
  return (
    <div className="playbar">
      <div className="playbar-row">
        {props.server && (
          <Segmented
            label="Data source"
            value={source}
            options={[
              { value: "recorded", label: "Recorded" },
              { value: "live", label: "Live" },
            ]}
            onChange={props.onSource}
          />
        )}
        {source === "recorded" ? (
          <Segmented
            label="Recorded run"
            value={props.runId}
            options={props.index.map((e) => ({ value: e.id, label: e.label }))}
            onChange={props.onRun}
          />
        ) : (
          props.server && <LiveControls {...props.server} live={live} />
        )}
      </div>
      <div className="playbar-row">
        <button
          type="button"
          className="button small"
          onClick={player.playing ? player.pause : player.play}
          disabled={!props.playable}
          data-testid="play"
        >
          {player.playing ? <PauseIcon /> : <PlayIcon />}
          {player.playing ? "Pause" : "Play"}
        </button>
        <input
          type="range"
          className="scrubber"
          min={0}
          max={1000}
          value={props.playable ? Math.round(player.position * 1000) : 1000}
          disabled={!props.playable}
          aria-label="Position in the run"
          aria-valuetext={`execution ${player.cursor} of ${props.execs}`}
          onChange={(e) => player.seekPosition(Number(e.target.value) / 1000)}
        />
        <span className="counter" data-testid="counter">
          {live.running && source === "live" ? "running" : `execution ${player.cursor.toLocaleString("en-US")}`} of{" "}
          {props.execs.toLocaleString("en-US")}
        </span>
      </div>
      {source === "live" && live.error && (
        <p className="error" role="alert">
          {live.error}
        </p>
      )}
    </div>
  );
}
