const STEPS = [
  {
    title: "Start with normal inputs",
    text: "A few ordinary examples of what a user types and what a tool sends back.",
  },
  {
    title: "Change them",
    text: "Heckle adds words, splices, cuts, repeats and inserts unusual characters.",
  },
  {
    title: "Run and check",
    text: "The agent runs with pretend tools, so nothing real is deleted or sent. Four checks look for problems.",
  },
  {
    title: "Keep what explores",
    text: "An input that reaches new code is saved and changed again. This is the coverage-guided part.",
  },
  {
    title: "Shrink each problem",
    text: "Words and characters are removed while the same problem still happens.",
  },
];

export function HowItWorks() {
  return (
    <ol className="steps">
      {STEPS.map((step) => (
        <li key={step.title} className="reveal">
          <h3>{step.title}</h3>
          <p>{step.text}</p>
        </li>
      ))}
    </ol>
  );
}
