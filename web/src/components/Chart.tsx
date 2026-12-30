import { useEffect, useRef, useState } from "react";
import { coverageSteps } from "../lib/run";
import type { BugEvent, Run } from "../types";

export interface Series {
  key: string;
  label: string;
  run: Run;
  cursor: number;
  current: boolean;
}

const PAD = { left: 36, right: 12, top: 12, bottom: 28 };

export function Chart(props: {
  series: Series[];
  execs: number;
  bugs: BugEvent[];
  height?: number;
  compact?: boolean;
  onBug?: (id: string) => void;
}) {
  const { series, execs, bugs, compact } = props;
  const height = props.height ?? 260;
  const box = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(600);
  const [hover, setHover] = useState<number | null>(null);

  useEffect(() => {
    const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width));
    observer.observe(box.current!);
    return () => observer.disconnect();
  }, []);

  const steps = series.map((s) => coverageSteps(s.run, s.cursor));
  const top = Math.max(10, ...series.map((s) => coverageSteps(s.run, s.run.meta.execs).at(-1)?.[1] ?? 0));
  const yMax = Math.ceil(top / 10) * 10;
  const inner = { w: Math.max(1, width - PAD.left - PAD.right), h: height - PAD.top - PAD.bottom };
  const logMax = Math.log(Math.max(execs, 2));
  const x = (i: number) => PAD.left + (Math.log(Math.max(i, 1)) / logMax) * inner.w;
  const y = (v: number) => PAD.top + inner.h - (v / yMax) * inner.h;
  const ticks = [1, 10, 100, 1000, 10000].filter((t) => t < execs).concat(execs);
  const at = (i: number, points: [number, number][]) =>
    points.filter(([index]) => index <= i).at(-1)?.[1] ?? 0;

  const path = (points: [number, number][], cursor: number) => {
    if (!points.length) return "";
    let d = `M${x(points[0][0])},${y(points[0][1])}`;
    for (const [i, value] of points.slice(1)) d += `H${x(i)}V${y(value)}`;
    return `${d}H${x(Math.max(cursor, 1))}`;
  };

  const summary = series
    .map((s, n) => `${s.label}: ${at(s.cursor, steps[n])} parts of the code reached after ${s.cursor} inputs`)
    .join(". ");

  return (
    <div className="chart" ref={box}>
      <svg
        width={width}
        height={height}
        role="img"
        aria-label={`Coverage over executions, logarithmic scale. ${summary}.`}
        onPointerMove={(e) => {
          if (compact) return;
          const offset = e.clientX - e.currentTarget.getBoundingClientRect().left - PAD.left;
          const share = Math.min(1, Math.max(0, offset / inner.w));
          setHover(Math.round(Math.exp(share * logMax)));
        }}
        onPointerLeave={() => setHover(null)}
      >
        {[0, 0.5, 1].map((share) => (
          <g key={share}>
            <line className="grid" x1={PAD.left} x2={width - PAD.right} y1={y(yMax * share)} y2={y(yMax * share)} />
            <text x={PAD.left - 8} y={y(yMax * share) + 4} textAnchor="end">
              {yMax * share}
            </text>
          </g>
        ))}
        {ticks
          .filter((t, i) => t === execs || x(execs) - x(t) > 40 || i === 0)
          .map((t) => (
            <text key={t} x={x(t)} y={height - 8} textAnchor={t === execs ? "end" : "middle"}>
              {t}
            </text>
          ))}
        {series.map((s, n) => (
          <path
            key={s.key}
            className={`series series-${s.key}${s.current ? " current" : ""}`}
            d={path(steps[n], s.cursor)}
          />
        ))}
        {bugs.map((bug) => {
          const current = series.findIndex((s) => s.current);
          if (current < 0) return null;
          return (
            <circle
              key={bug.id}
              className="bug-mark"
              cx={x(bug.i)}
              cy={y(at(bug.i, steps[current]))}
              r={compact ? 3 : 5}
              onClick={() => props.onBug?.(bug.id)}
            >
              <title>{`${bug.kind} (${bug.detail}) first found at execution ${bug.i}`}</title>
            </circle>
          );
        })}
        {hover !== null && <line className="crosshair" x1={x(hover)} x2={x(hover)} y1={PAD.top} y2={y(0)} />}
      </svg>
      {!compact && (
        <div className="legend">
          {series.map((s, n) => (
            <span key={s.key}>
              <i className={`swatch series-${s.key}`} />
              {s.label}
              <b>{at(Math.min(hover ?? s.cursor, s.cursor), steps[n])}</b>
            </span>
          ))}
          <span className="quiet">
            {hover !== null ? `at input ${hover}` : "code reached by number of inputs (the scale is stretched at the start)"}
          </span>
        </div>
      )}
    </div>
  );
}
