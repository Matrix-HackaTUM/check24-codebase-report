import { useState } from "react";
import { Finding } from "./data";

const TYPE_NAME: Record<Finding["type"], string> = {
  "module-cycle": "Module cycle",
  "class-cycle": "Class cycle",
  "god-class": "God class",
  hotspot: "Hotspot",
  "layer-violation": "Layer violation",
};

type Props = {
  findings: Finding[];
  selected: string | null;
  onSelect: (id: string | null) => void;
};

export function FindingList({ findings, selected, onSelect }: Props) {
  const [showAll, setShowAll] = useState(false);
  const headline = findings.filter((f) => f.headline);
  const rest = findings.filter((f) => !f.headline);

  return (
    <aside className="findings" aria-label="Findings">
      <h2>Fix first</h2>
      <p className="keys muted">Press j and k to step through findings, Esc to close one.</p>
      <ol className="finding-list">
        {headline.map((f) => (
          <Item key={f.id} f={f} selected={selected === f.id} onSelect={onSelect} />
        ))}
      </ol>
      <button className="link-button" onClick={() => setShowAll((v) => !v)} aria-expanded={showAll}>
        {showAll ? "Hide the other findings" : `Show the other ${rest.length} findings`}
      </button>
      {showAll && (
        <ol className="finding-list secondary" start={headline.length + 1}>
          {rest.map((f) => (
            <Item key={f.id} f={f} selected={selected === f.id} onSelect={onSelect} />
          ))}
        </ol>
      )}
    </aside>
  );
}

function Item({ f, selected, onSelect }: { f: Finding; selected: boolean; onSelect: (id: string | null) => void }) {
  return (
    <li>
      <button
        className="finding-item"
        aria-pressed={selected}
        onClick={() => onSelect(selected ? null : f.id)}
      >
        <span className="rank">{f.rank}</span>
        <span className="finding-text">
          <span className="finding-title">{f.title}</span>
          <span className="finding-meta">
            <span className={`sev sev-${f.severity}`} aria-hidden="true" />
            {capitalize(f.severity)}, {TYPE_NAME[f.type].toLowerCase()}
          </span>
        </span>
      </button>
    </li>
  );
}

function capitalize(s: string) {
  return s.charAt(0).toUpperCase() + s.slice(1);
}
