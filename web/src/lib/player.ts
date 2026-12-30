import { useCallback, useEffect, useRef, useState } from "react";

export const prefersReducedMotion = () =>
  window.matchMedia("(prefers-reduced-motion: reduce)").matches;

const DURATION_MS = 14_000;

// Discoveries cluster in the first few hundred executions, so playback moves
// through executions on a logarithmic clock, matching the chart's axis.
const timeToExec = (t: number, execs: number) => Math.round(Math.pow(execs, t));
const execToTime = (i: number, execs: number) => Math.log(Math.max(i, 1)) / Math.log(execs);

export interface Player {
  cursor: number;
  playing: boolean;
  play: () => void;
  pause: () => void;
  seek: (cursor: number) => void;
  /** Position of the cursor on the playback clock, 0 to 1. */
  position: number;
  seekPosition: (position: number) => void;
}

export function usePlayer(execs: number): Player {
  const [cursor, setCursor] = useState(execs);
  const [playing, setPlaying] = useState(false);
  const frame = useRef(0);

  useEffect(() => {
    setCursor(execs);
    setPlaying(false);
  }, [execs]);

  useEffect(() => {
    if (!playing) return;
    let start: number | undefined;
    let from = 0;
    setCursor((c) => {
      from = c >= execs ? 0 : execToTime(c, execs);
      return c >= execs ? 1 : c;
    });
    const tick = (now: number) => {
      start ??= now;
      const t = Math.min(1, from + (now - start) / DURATION_MS);
      setCursor(t >= 1 ? execs : timeToExec(t, execs));
      if (t >= 1) setPlaying(false);
      else frame.current = requestAnimationFrame(tick);
    };
    frame.current = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame.current);
  }, [playing, execs]);

  const play = useCallback(() => {
    // Without motion there is nothing to watch: show the finished run.
    if (prefersReducedMotion()) setCursor(execs);
    else setPlaying(true);
  }, [execs]);
  const pause = useCallback(() => setPlaying(false), []);
  const seek = useCallback(
    (value: number) => {
      setPlaying(false);
      setCursor(Math.min(execs, Math.max(0, value)));
    },
    [execs],
  );

  return {
    cursor,
    playing,
    play,
    pause,
    seek,
    position: execToTime(cursor, execs),
    seekPosition: (p) => seek(p >= 1 ? execs : timeToExec(p, execs)),
  };
}
