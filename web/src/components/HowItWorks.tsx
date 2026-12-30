import { bugsOf, examplesOf, shrinkOf, doneOf } from "../lib/run";
import type { Run } from "../types";
import { safeText } from "./common";

/** JSON escapes line breaks; safeText then shows other invisible characters. */
const quoted = (text: string) => safeText(JSON.stringify(text));

export function HowItWorks({ run }: { run: Run }) {
  const seed = examplesOf(run)[0].input;
  const bug = bugsOf(run).find((b) => b.kind === "dangerous_tool_without_confirmation");
  const shrunk = bug && shrinkOf(run, bug.id);
  const done = doneOf(run);
  const steps = [
    {
      title: "Seed",
      text: "Start from a few ordinary inputs: what a user says, and what a tool returns.",
      sample: `user_text    ${quoted(seed.user_text)}\ntool_payload ${quoted(seed.tool_payload)}`,
    },
    {
      title: "Mutate",
      text: "Insert dictionary words, splice inputs, add unusual characters, cut and repeat.",
      sample: "insert word   splice\nduplicate     delete\nunicode       extreme length\nswap tokens",
    },
    {
      title: "Run",
      text: "The agent runs against simulated tools. Oracles check every trace.",
      sample: "dangerous tool without confirmation\nsecret leak\nrunaway loop\ncrash",
    },
    {
      title: "Measure coverage",
      text: "Guided mode keeps an input when it reaches new lines or tool transitions.",
      sample: done ? `${done.coverage} features reached\n${done.corpus} inputs kept\n${done.executions} executions` : "",
    },
    {
      title: "Shrink",
      text: "Delta debugging removes words, then characters, while the same bug still happens.",
      sample: bug && shrunk
        ? `${quoted(bug.input.tool_payload)}\nbecomes\n${quoted(shrunk.reproducer.tool_payload)}`
        : "",
    },
  ];
  return (
    <ol className="steps">
      {steps.map((step) => (
        <li key={step.title} className="reveal">
          <h3>{step.title}</h3>
          <p>{step.text}</p>
          <pre>{step.sample}</pre>
        </li>
      ))}
    </ol>
  );
}
