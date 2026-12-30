import type { ReactNode } from "react";

// Enough Python highlighting for the demo agents; not a general lexer.
const TOKEN =
  /(#.*$)|([rfb]{0,2}"""|""")|([rfb]{0,2}"(?:\\.|[^"\\])*"|[rfb]{0,2}'(?:\\.|[^'\\])*')|\b(def|return|if|elif|else|for|while|in|not|and|or|from|import|as|raise|True|False|None|class|with|try|except)\b|\b(\d+)\b|(\w+)(?=\()/g;
const KINDS = ["comment", "string", "string", "keyword", "number", "call"];

export function highlight(lines: string[]): ReactNode[] {
  let inDocstring = false;
  return lines.map((line) => {
    if (inDocstring || line.trimStart().startsWith('"""')) {
      const quotes = line.split('"""').length - 1;
      if (quotes % 2 === 1) inDocstring = !inDocstring;
      return <span className="tok-string">{line}</span>;
    }
    const out: ReactNode[] = [];
    let last = 0;
    for (const match of line.matchAll(TOKEN)) {
      const kind = KINDS[match.slice(1).findIndex((group) => group !== undefined)];
      out.push(line.slice(last, match.index));
      out.push(
        <span key={match.index} className={`tok-${kind}`}>
          {match[0]}
        </span>,
      );
      last = match.index + match[0].length;
    }
    out.push(line.slice(last));
    return <>{out}</>;
  });
}
