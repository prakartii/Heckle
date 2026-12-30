import { useCallback, useEffect, useRef, useState } from "react";
import type { Meta, Mode, Run, RunEvent } from "../types";

export interface LiveConfig {
  agent: string;
  mode: Mode;
  seed: number;
  execs: number;
}

type Message =
  | { type: "meta"; meta: Meta }
  | { type: "error"; message: string }
  | RunEvent;

export interface Live {
  run: Run | null;
  running: boolean;
  error: string | null;
  start: (config: LiveConfig) => void;
  stop: () => void;
}

export function useLive(): Live {
  const [run, setRun] = useState<Run | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const source = useRef<EventSource | null>(null);

  const stop = useCallback(() => {
    source.current?.close();
    source.current = null;
    setRunning(false);
  }, []);

  useEffect(() => stop, [stop]);

  const start = useCallback(
    (config: LiveConfig) => {
      stop();
      setRun(null);
      setError(null);
      setRunning(true);
      const query = new URLSearchParams({
        agent: config.agent,
        mode: config.mode,
        seed: String(config.seed),
        execs: String(config.execs),
      });
      const events = new EventSource(`api/fuzz?${query}`);
      source.current = events;
      events.onmessage = (message) => {
        const data = JSON.parse(message.data as string) as Message;
        if (data.type === "meta") setRun({ meta: data.meta, events: [] });
        else if (data.type === "error") {
          setError(data.message);
          stop();
        } else {
          setRun((r) => r && { ...r, events: [...r.events, data] });
          // Closing here stops EventSource from reconnecting and starting over.
          if (data.type === "done") stop();
        }
      };
      events.onerror = () => {
        setError(
          "The live run stopped. Check that `heckle serve` is running and no other run is in progress.",
        );
        stop();
      };
    },
    [stop],
  );

  return { run, running, error, start, stop };
}
