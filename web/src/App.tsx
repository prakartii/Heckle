import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { BugDetail } from "./components/BugDetail";
import type { Series } from "./components/Chart";
import { CodeCard } from "./components/CodeCard";
import { Compare } from "./components/Compare";
import type { Source } from "./components/common";
import { Hero } from "./components/Hero";
import { HowItWorks } from "./components/HowItWorks";
import { Mark, MoonIcon, SearchIcon, SunIcon } from "./components/icons";
import { Palette, type Command } from "./components/Palette";
import { Playbar, type Origin } from "./components/Playbar";
import { RunView } from "./components/RunView";
import { TryIt } from "./components/TryIt";
import { UseIt } from "./components/UseIt";
import { loadRecorded, serverInfo, type Recorded, type ServerInfo } from "./lib/data";
import { REPO } from "./lib/links";
import { useLive } from "./lib/live";
import { goTo, useMotion } from "./lib/motion";
import { usePlayer } from "./lib/player";
import { bugsOf, doneOf, reached, shrinkOf, snapshot, titleOf } from "./lib/run";
import { useTheme } from "./lib/theme";
import type { Mode, Run } from "./types";

const SECTIONS = [
  { id: "how", label: "How it works" },
  { id: "run", label: "Watch a run" },
  { id: "code", label: "Code" },
  { id: "bug", label: "One problem" },
  { id: "try", label: "Examples" },
  { id: "compare", label: "Results" },
  { id: "use", label: "Use it" },
];
const BADGE = `${REPO}/actions/workflows/ci.yml/badge.svg?branch=main`;

function Demo({ data, server }: { data: Recorded; server: ServerInfo }) {
  const [theme, toggleTheme] = useTheme();
  const [runId, setRunId] = useState(data.index[0].id);
  const [source, setSource] = useState<Origin>("recorded");
  const [selected, setSelected] = useState<string | null>(null);
  const [palette, setPalette] = useState(false);
  const live = useLive();
  const history = useRef<Partial<Record<Mode, Run>>>({});
  useMotion(true);

  const agents = server.live ? (server.agents ?? []) : null;
  const liveRun = source === "live" ? live.run : null;
  const run = liveRun ?? data.runs[runId];
  const origin: Source = liveRun ? "live run" : "recorded run";
  const running = source === "live" && live.running;
  const player = usePlayer(run.meta.execs);
  const cursor = running ? reached(run) : player.cursor;
  const state = useMemo(() => snapshot(run, cursor), [run, cursor]);
  if (liveRun && doneOf(liveRun)) history.current[liveRun.meta.mode] = liveRun;

  // Comparable runs share a chart; the selected one is drawn on top.
  const series: Series[] = liveRun
    ? [
        ...Object.values(history.current)
          .filter(
            (other) =>
              other.meta.mode !== liveRun.meta.mode &&
              other.meta.agent === liveRun.meta.agent &&
              other.meta.execs === liveRun.meta.execs &&
              other.meta.seed === liveRun.meta.seed,
          )
          .map((other) => ({
            key: other.meta.mode,
            label: `${other.meta.mode} (live)`,
            run: other,
            cursor,
            current: false,
          })),
        { key: liveRun.meta.mode, label: `${liveRun.meta.mode} (live)`, run: liveRun, cursor, current: true },
      ]
    : data.index
        .filter((e) => e.id !== "fixed" || runId === "fixed")
        .map((e) => ({
          key: e.id,
          label: e.id === "fixed" ? "fixed agent" : e.id,
          run: data.runs[e.id],
          cursor,
          current: e.id === runId,
        }))
        .sort((a, b) => Number(a.current) - Number(b.current));

  const bug = state.bugs.find((b) => b.id === selected) ?? state.bugs[0];

  const selectBug = useCallback((id: string) => {
    setSelected(id);
    requestAnimationFrame(() => goTo("bug"));
  }, []);

  const pickRun = (id: string) => {
    setSource("recorded");
    setRunId(id);
    setSelected(null);
  };

  const playRecorded = () => {
    if (source !== "recorded") pickRun(runId);
    goTo("run");
    player.play();
  };

  // Attached before the first paint, so the shortcut works as soon as the page shows.
  useLayoutEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPalette((open) => !open);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const commands: Command[] = [
    { id: "play", group: "Playback", label: player.playing ? "Pause" : "Play the current run", run: player.playing ? player.pause : () => { goTo("run"); player.play(); } },
    ...data.index.map((e) => ({
      id: `run-${e.id}`,
      group: "Switch run or mode",
      label: e.label,
      run: () => { pickRun(e.id); goTo("run"); },
    })),
    ...bugsOf(run).map((b) => ({
      id: `bug-${b.id.replace(/\W/g, "-")}`,
      group: "Jump to bug",
      label: `${titleOf(b.kind)} (${b.detail})`,
      run: () => { player.seek(run.meta.execs); selectBug(b.id); },
    })),
    ...SECTIONS.map((s) => ({ id: `go-${s.id}`, group: "Go to", label: s.label, run: () => goTo(s.id) })),
    { id: "theme", group: "View", label: `Use ${theme === "light" ? "dark" : "light"} theme`, run: toggleTheme },
    { id: "github", group: "View", label: "Open GitHub repository", run: () => window.open(REPO, "_blank", "noopener") },
  ];

  return (
    <>
      <a className="skip" href="#run">
        Skip to the test run
      </a>
      <header className="site-header">
        <div className="wrap">
          <a className="brand" href="#top">
            <Mark />
            <span>heckle</span>
          </a>
          <nav aria-label="Sections">
            {SECTIONS.filter((s) => s.id !== "bug" && s.id !== "code").map((s) => (
              <a key={s.id} href={`#${s.id}`}>
                {s.label}
              </a>
            ))}
          </nav>
          <div className="header-actions">
            <button type="button" className="button small ghost" onClick={() => setPalette(true)} aria-label="Ctrl K, open command palette">
              <SearchIcon />
              <kbd>Ctrl K</kbd>
            </button>
            <button
              type="button"
              className="button small ghost"
              onClick={toggleTheme}
              aria-label={`Use ${theme === "light" ? "dark" : "light"} theme`}
              data-testid="theme"
            >
              {theme === "light" ? <MoonIcon /> : <SunIcon />}
            </button>
            <a className="button small" href={REPO}>
              GitHub
            </a>
          </div>
        </div>
      </header>

      <main id="top">
        <div className="wrap">
          <Hero run={data.runs[data.index[0].id]} onPlay={playRecorded} onUse={() => goTo("use")} />
        </div>

        <div className="wrap">
          <section id="how" aria-labelledby="how-title">
            <div className="section-head reveal">
              <h2 id="how-title">How it works</h2>
              <p>Five steps, repeated thousands of times.</p>
            </div>
            <HowItWorks />
          </section>
        </div>

        <div className="workbench">
          <div className="wrap">
            <p className="workbench-intro">
              Choose a run, then press Play or drag the slider. “Guided” learns from the code each
              input reaches, “random” does not, and the fixed agent is the same agent with its bugs
              repaired.
            </p>
            <Playbar
              source={source}
              onSource={setSource}
              server={agents && agents.length ? { agents, maxExecs: server.maxExecs ?? 5000 } : null}
              live={live}
              index={data.index}
              runId={runId}
              onRun={pickRun}
              player={player}
              execs={run.meta.execs}
              playable={!running}
            />
            <section id="run" aria-labelledby="run-title">
              <div className="section-head reveal">
                <h2 id="run-title">Watch a run</h2>
                <p>Press Play. Problems appear as the run finds them. Select one to see what caused it.</p>
              </div>
              <RunView
                series={series}
                execs={run.meta.execs}
                state={state}
                source={origin}
                running={running}
                selected={bug?.id ?? null}
                onSelect={selectBug}
              />
            </section>
            <section id="code" aria-labelledby="code-title">
              <div className="section-head reveal">
                <h2 id="code-title">The code being tested</h2>
                <p>A line turns green the first time any input makes it run. The log underneath lists what happened.</p>
              </div>
              <CodeCard run={run} state={state} source={origin} />
            </section>
            <section id="bug" aria-labelledby="bug-title">
              <div className="section-head reveal">
                <h2 id="bug-title">Why it happened</h2>
                <p>The problem you selected above, in plain terms, with the shortest input that causes it.</p>
              </div>
              {bug ? (
                <BugDetail
                  key={`${origin}-${run.meta.mode}-${run.meta.agent}-${bug.id}`}
                  bug={bug}
                  shrink={shrinkOf(run, bug.id)}
                  hits={doneOf(run)?.hits[bug.id]}
                  source={origin}
                />
              ) : (
                <p className="empty panel">
                  {state.cursor >= run.meta.execs && !running
                    ? "This run found no problems, so there is nothing to shrink."
                    : "No problem has been found at this point in the run."}
                </p>
              )}
            </section>
          </div>
        </div>

        <div className="wrap">
          <section id="try" aria-labelledby="try-title">
            <div className="section-head reveal">
              <h2 id="try-title">What one input does</h2>
              <p>Each test has two parts: what the user types, and what a tool sends back. An attacker can hide instructions in the second.</p>
            </div>
            <TryIt key={`${runId}-${agents?.length ?? 0}`} run={data.runs[runId]} agents={agents} />
          </section>
          <section id="compare" aria-labelledby="compare-title">
            <div className="section-head reveal">
              <h2 id="compare-title">Does learning from the code help?</h2>
              <p>We repeated the test many times with and without it. This part is for the curious.</p>
            </div>
            <Compare data={data.benchmark} />
          </section>
          <section id="use" aria-labelledby="use-title">
            <div className="section-head reveal">
              <h2 id="use-title">Test your own agent</h2>
              <p>Three steps, all on your computer. Heckle works with agents written in Python.</p>
            </div>
            <UseIt />
          </section>
        </div>
      </main>

      <footer>
        <div className="wrap">
          <span className="brand">
            <Mark />
            <span>heckle</span>
          </span>
          <a href={REPO}>Source on GitHub</a>
          <a href={`${REPO}/blob/main/LICENSE`}>MIT license</a>
          <a href={`${REPO}/actions/workflows/ci.yml`}>
            <img src={BADGE} alt="Status of the tests on the main branch" height={20} />
          </a>
          <span className="quiet">
            Recorded with Heckle {data.runs[data.index[0].id].meta.heckle} and Python{" "}
            {data.runs[data.index[0].id].meta.python}.
          </span>
        </div>
      </footer>
      <Palette open={palette} onClose={() => setPalette(false)} commands={commands} />
    </>
  );
}

export function App() {
  const [loaded, setLoaded] = useState<{ data: Recorded; server: ServerInfo } | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([loadRecorded(), serverInfo()])
      .then(([data, server]) => setLoaded({ data, server }))
      .catch((e: Error) => setError(e.message));
  }, []);

  if (error)
    return (
      <p className="boot error" role="alert">
        The saved test runs did not load. Reload the page to try again. ({error})
      </p>
    );
  if (!loaded)
    return (
      <p className="boot" role="status">
        Loading recorded runs
      </p>
    );
  return <Demo {...loaded} />;
}
