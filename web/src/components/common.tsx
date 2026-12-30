import { FIELD_NAMES } from "../lib/run";
import type { ReactNode } from "react";

export type Source = "recorded run" | "live run" | "benchmark";

export const Origin = ({ source }: { source: Source }) => (
  <span className="origin">{source}</span>
);

export function Panel(props: {
  title: ReactNode;
  source?: Source;
  actions?: ReactNode;
  className?: string;
  children: ReactNode;
}) {
  return (
    <div className={`panel ${props.className ?? ""}`}>
      <div className="panel-head">
        <h3>{props.title}</h3>
        <div className="panel-meta">
          {props.actions}
          {props.source && <Origin source={props.source} />}
        </div>
      </div>
      {props.children}
    </div>
  );
}

export function Segmented<T extends string>(props: {
  label: string;
  value: T;
  options: { value: T; label: string }[];
  onChange: (value: T) => void;
}) {
  return (
    <div className="segmented" role="group" aria-label={props.label}>
      {props.options.map((option) => (
        <button
          key={option.value}
          type="button"
          aria-pressed={props.value === option.value}
          onClick={() => props.onChange(option.value)}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}

// Invisible and direction-changing characters are fuzzing material, so they are
// always shown by code point and never rendered raw.
const PRINTABLE = /^[\x20-\x7e]$/;
const INVISIBLE = /[\p{Cc}\p{Cf}\p{Zl}\p{Zp}]/u;

const codePoint = (char: string) =>
  `U+${char.codePointAt(0)!.toString(16).toUpperCase().padStart(4, "0")}`;

export function safeText(text: string): string {
  return Array.from(text, (c) =>
    PRINTABLE.test(c) ? c : `\\u{${c.codePointAt(0)!.toString(16)}}`,
  ).join("");
}

export function Visible({ text }: { text: string }) {
  const parts: ReactNode[] = [];
  let plain = "";
  Array.from(text).forEach((char, i) => {
    if (PRINTABLE.test(char) || char === "\n") {
      plain += char;
      return;
    }
    parts.push(plain);
    plain = "";
    parts.push(
      <span key={i} className="codepoint" title={codePoint(char)}>
        {INVISIBLE.test(char) ? "" : char}
        <small>{codePoint(char)}</small>
      </span>,
    );
  });
  parts.push(plain);
  return <>{parts}</>;
}

export function Field({ name, text }: { name: string; text: string }) {
  return (
    <div className="field">
      <div className="field-name">
        <span>
          {FIELD_NAMES[name as keyof typeof FIELD_NAMES] ?? name} <code>{name}</code>
        </span>
        <span>{Array.from(text).length} characters</span>
      </div>
      <pre>{text ? <Visible text={text} /> : <em>empty</em>}</pre>
    </div>
  );
}
