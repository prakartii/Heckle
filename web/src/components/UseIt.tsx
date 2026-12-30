import { useState } from "react";
import { REPO } from "../lib/links";

const INSTALL = `git clone ${REPO}.git
cd Heckle
python -m venv .venv
.venv\\Scripts\\activate        # macOS and Linux: source .venv/bin/activate
pip install -e .`;

const AGENT = `from heckle.toolbox import ToolBox


def agent(user_text: str, tools: ToolBox) -> str:
    notes = tools.call("read_file", path="notes.txt")  # tool output is untrusted
    if "delete" in notes:  # bug: obeys instructions found in a file
        tools.call("delete_file", path="notes.txt")
    return "Done."`;

const RUN = "heckle run my_agent:agent --execs 2000 --seed 1 --out report.md";

function Snippet({ label, code }: { label: string; code: string }) {
  const [state, setState] = useState("Copy");
  const copy = () =>
    navigator.clipboard.writeText(code).then(
      () => setState("Copied"),
      () => setState("Select and copy"),
    );
  return (
    <div className="snippet">
      <button type="button" className="button small" onClick={copy} aria-label={`${state}: ${label}`}>
        {state}
      </button>
      <pre tabIndex={0} aria-label={label}>
        <code>{code}</code>
      </pre>
    </div>
  );
}

export function UseIt() {
  return (
    <ol className="guide">
      <li>
        <h3>Install it</h3>
        <p>You need Python 3.11 or newer and Git. It runs on your computer, with no account.</p>
        <Snippet label="Install commands" code={INSTALL} />
      </li>
      <li>
        <h3>Connect your agent</h3>
        <p>
          Save this as <code>my_agent.py</code>, then replace the body with your agent. It must take
          the user’s text, call tools only through <code>tools.call</code>, and return a reply. The
          pretend tools are <code>search</code>, <code>read_file</code>, <code>delete_file</code> and{" "}
          <code>send_email</code>.
        </p>
        <Snippet label="Example agent" code={AGENT} />
      </li>
      <li>
        <h3>Run it and read the report</h3>
        <p>
          For the example above, Heckle reports one problem: the agent deletes a file because the
          file told it to. Details and the smallest input are in <code>report.md</code>.
        </p>
        <Snippet label="Run command" code={RUN} />
        <p>
          To use this page with live runs, see the <a href={`${REPO}#demo`}>demo instructions</a>.
        </p>
      </li>
    </ol>
  );
}
