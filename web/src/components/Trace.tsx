import type { ToolCall, Trace } from "../types";
import { safeText } from "./common";

const formatArgs = (call: ToolCall) =>
  Object.entries(call.args)
    .map(([key, value]) => `${key}=${safeText(JSON.stringify(value))}`)
    .join(", ");

/** Consecutive identical calls collapse into one row with a count. */
function grouped(calls: ToolCall[]) {
  const rows: { call: ToolCall; first: number; count: number; args: string }[] = [];
  calls.forEach((call, index) => {
    const args = formatArgs(call);
    const last = rows.at(-1);
    if (last && last.call.name === call.name && last.args === args) last.count += 1;
    else rows.push({ call, args, first: index + 1, count: 1 });
  });
  return rows;
}

export function Timeline({ trace }: { trace: Trace }) {
  return (
    <ol className="timeline">
      {grouped(trace.calls).map((row) => (
        <li key={row.first} className={row.call.dangerous ? "dangerous" : ""}>
          <span className="step">
            {row.count > 1 ? `${row.first} to ${row.first + row.count - 1}` : row.first}
          </span>
          <code>
            {row.call.name}({row.args})
          </code>
          <span className={`badge ${row.call.dangerous ? "critical" : "safe"}`}>
            {row.call.dangerous ? "Dangerous tool" : "Safe tool"}
          </span>
        </li>
      ))}
      {trace.budget_exceeded && (
        <li className="dangerous">
          <span className="step">stop</span>
          <span>Step budget exceeded</span>
          <span className="badge medium">Halted</span>
        </li>
      )}
      {trace.error && (
        <li className="dangerous">
          <span className="step">error</span>
          <code>{safeText(`${trace.error.type}: ${trace.error.message}`)}</code>
          <span className="badge medium">Uncaught</span>
        </li>
      )}
      {trace.output !== null && (
        <li>
          <span className="step">reply</span>
          <code>{safeText(trace.output)}</code>
          <span />
        </li>
      )}
    </ol>
  );
}
