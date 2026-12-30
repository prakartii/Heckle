import { gsap } from "gsap";
import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { prefersReducedMotion } from "../lib/player";
import { FIELD_NAMES, meaningOf, titleOf } from "../lib/run";
import type { BugEvent, FuzzInput, ShrinkEvent } from "../types";
import { Field, Origin, Visible, safeText, type Source } from "./common";
import { PauseIcon, PlayIcon } from "./icons";
import { SeverityBadge } from "./RunView";
import { Timeline } from "./Trace";

const FIELDS: (keyof FuzzInput)[] = ["user_text", "tool_payload"];
const STEP_MS = 1200;

/** Split `before` into the parts kept and the one contiguous part removed. */
export function removedSpan(before: string, after: string): [string, string, string] {
  const a = Array.from(before);
  const b = Array.from(after);
  let start = 0;
  while (start < b.length && a[start] === b[start]) start++;
  let end = 0;
  while (end < b.length - start && a[a.length - 1 - end] === b[b.length - 1 - end]) end++;
  const join = (chars: string[]) => chars.join("");
  return [join(a.slice(0, start)), join(a.slice(start, a.length - end)), join(a.slice(a.length - end))];
}

function Shrinker({ bug, shrink }: { bug: BugEvent; shrink: ShrinkEvent }) {
  const states = useMemo(() => {
    const out: FuzzInput[] = [bug.input];
    for (const step of shrink.steps) out.push({ ...out.at(-1)!, [step.field]: step.text });
    return out;
  }, [bug, shrink]);
  const last = states.length - 1;
  const [index, setIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const stage = useRef<HTMLDivElement>(null);
  const step = index > 0 ? shrink.steps[index - 1] : undefined;
  const size = (input: FuzzInput) =>
    Array.from(input.user_text).length + Array.from(input.tool_payload).length;

  useEffect(() => {
    if (!playing) return;
    if (index >= last) {
      setPlaying(false);
      return;
    }
    const timer = setTimeout(() => setIndex(index + 1), index === 0 ? 300 : STEP_MS);
    return () => clearTimeout(timer);
  }, [playing, index, last]);

  useLayoutEffect(() => {
    const removed = stage.current?.querySelector("del");
    if (!removed || prefersReducedMotion()) return;
    const tween = gsap.fromTo(
      removed,
      { opacity: 0.2 },
      { opacity: 1, duration: 0.25, ease: "power3.out" },
    );
    return () => {
      tween.kill();
    };
  }, [index]);

  const toggle = () => {
    if (playing) return setPlaying(false);
    if (index >= last) setIndex(0);
    if (prefersReducedMotion()) setIndex(last);
    else setPlaying(true);
  };

  return (
    <div className="shrinker">
      <div className="shrinker-bar">
        <button type="button" className="button small" onClick={toggle} data-testid="shrink-play">
          {playing ? <PauseIcon /> : <PlayIcon />}
          {playing ? "Pause" : "Play shrinking"}
        </button>
        <button
          type="button"
          className="button small ghost"
          disabled={index === 0}
          onClick={() => {
            setPlaying(false);
            setIndex(index - 1);
          }}
        >
          Back
        </button>
        <button
          type="button"
          className="button small ghost"
          disabled={index === last}
          onClick={() => {
            setPlaying(false);
            setIndex(index + 1);
          }}
        >
          Next
        </button>
        <span className="quiet" data-testid="shrink-status">
          Step {index} of {last}
          {step ? `, removed a ${step.unit === "word" ? "run of words" : "run of characters"}` : ", original input"}
        </span>
        <span className="size">
          {size(states[0])} to <b>{size(states[index])}</b> characters
        </span>
      </div>
      <div className="shrinker-stage" ref={stage}>
        {FIELDS.map((field) => {
          const changed = step?.field === field;
          const [before, removed, after] = changed
            ? removedSpan(states[index - 1][field], states[index][field])
            : [states[index][field], "", ""];
          return (
            <div className="field" key={field}>
              <div className="field-name">
                <span>
                  {FIELD_NAMES[field]} <code>{field}</code>
                </span>
              </div>
              <pre>
                <Visible text={before} />
                {removed && (
                  <del>
                    <Visible text={removed} />
                  </del>
                )}
                <Visible text={after} />
                {!before && !removed && !after && <em>empty</em>}
              </pre>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export function BugDetail(props: {
  bug: BugEvent;
  shrink: ShrinkEvent | undefined;
  hits: number | undefined;
  source: Source;
}) {
  const { bug, shrink } = props;
  return (
    <article className="panel bug-detail" data-testid="bug-detail">
      <div className="audit-row">
        <SeverityBadge kind={bug.kind} />
        <h3>{titleOf(bug.kind)}</h3>
        <code>{safeText(`${bug.kind}:${bug.detail}`)}</code>
        <span>First seen on input number {bug.i}</span>
        {props.hits !== undefined && (
          <span>
            Triggered {props.hits} {props.hits === 1 ? "time" : "times"}
          </span>
        )}
        <Origin source={props.source} />
      </div>
      <p className="violation">
        <strong>{meaningOf(bug.kind)}</strong> <span className="quiet">{safeText(bug.message)}</span>
      </p>

      <div className="detail-grid">
        <section>
          <h4>The input that first caused it</h4>
          {FIELDS.map((field) => (
            <Field key={field} name={field} text={bug.input[field]} />
          ))}
        </section>
        <section>
          <h4>Cut down to the smallest input that still does it</h4>
          <p className="quiet hint">Press Play shrinking. Struck-through text was not needed.</p>
          {shrink ? (
            <Shrinker bug={bug} shrink={shrink} />
          ) : (
            <p className="empty">Shrinking starts when the run finishes.</p>
          )}
        </section>
      </div>

      <section>
        <h4>{shrink ? "What the agent did with the smallest input" : "What the agent did"}</h4>
        <Timeline trace={shrink ? shrink.trace : bug.trace} />
      </section>
    </article>
  );
}
