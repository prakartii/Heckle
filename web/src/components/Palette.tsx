import { useEffect, useRef, useState } from "react";

export interface Command {
  id: string;
  label: string;
  group: string;
  run: () => void;
}

export function Palette(props: { open: boolean; onClose: () => void; commands: Command[] }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(0);
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  const matches = props.commands.filter((c) => {
    const text = `${c.group} ${c.label}`.toLowerCase();
    return words.every((w) => text.includes(w));
  });

  useEffect(() => {
    const node = dialog.current!;
    if (props.open && !node.open) {
      setQuery("");
      setActive(0);
      node.showModal();
    } else if (!props.open && node.open) node.close();
  }, [props.open]);

  useEffect(() => {
    dialog.current?.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: "nearest" });
  }, [active]);

  const choose = (command: Command | undefined) => {
    if (!command) return;
    props.onClose();
    // After the dialog has closed and returned focus.
    requestAnimationFrame(command.run);
  };

  return (
    <dialog
      ref={dialog}
      className="palette"
      aria-label="Command palette"
      onClose={props.onClose}
      onClick={(e) => e.target === dialog.current && props.onClose()}
    >
      <input
        role="combobox"
        aria-expanded="true"
        aria-controls="palette-list"
        aria-activedescendant={matches[active] ? `cmd-${matches[active].id}` : undefined}
        aria-label="Search commands"
        placeholder="Search commands"
        value={query}
        onChange={(e) => {
          setQuery(e.target.value);
          setActive(0);
        }}
        onKeyDown={(e) => {
          if (e.key === "ArrowDown" || e.key === "ArrowUp") {
            e.preventDefault();
            const step = e.key === "ArrowDown" ? 1 : -1;
            setActive((a) => (matches.length ? (a + step + matches.length) % matches.length : 0));
          } else if (e.key === "Enter") {
            e.preventDefault();
            choose(matches[active]);
          }
        }}
      />
      <ul id="palette-list" role="listbox" aria-label="Commands" data-lenis-prevent>
        {matches.map((command, i) => (
          <li
            key={command.id}
            id={`cmd-${command.id}`}
            role="option"
            aria-selected={i === active}
            onPointerMove={() => setActive(i)}
            onClick={() => choose(command)}
          >
            <span>{command.label}</span>
            <span className="quiet">{command.group}</span>
          </li>
        ))}
      </ul>
      {matches.length === 0 && <p className="empty">No command matches.</p>}
    </dialog>
  );
}
