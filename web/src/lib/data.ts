import type { Benchmark, Run, RunIndexEntry } from "../types";

async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(path);
  if (!response.ok) throw new Error(`${path} returned HTTP ${response.status}`);
  return (await response.json()) as T;
}

export interface Recorded {
  index: RunIndexEntry[];
  runs: Record<string, Run>;
  benchmark: Benchmark;
}

export async function loadRecorded(): Promise<Recorded> {
  const index = await getJson<RunIndexEntry[]>("runs/index.json");
  const [runs, benchmark] = await Promise.all([
    Promise.all(index.map((entry) => getJson<Run>(`runs/${entry.file}`))),
    getJson<Benchmark>("data/benchmark.json"),
  ]);
  return { index, runs: Object.fromEntries(index.map((e, i) => [e.id, runs[i]])), benchmark };
}

export interface ServerInfo {
  live: boolean;
  agents?: string[];
  maxExecs?: number;
}

/** `heckle serve` answers this path itself; the static site ships `{"live": false}`. */
export async function serverInfo(): Promise<ServerInfo> {
  try {
    return await getJson<ServerInfo>("data/server.json");
  } catch {
    return { live: false };
  }
}
