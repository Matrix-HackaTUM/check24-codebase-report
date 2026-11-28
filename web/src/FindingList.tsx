import { useMemo, useState } from "react";
import { Finding } from "./data";
import { TypeIcon } from "./Icons";

const TYPE_NAME: Record<Finding["type"], string> = {
  "module-cycle": "Module cycle",
  "class-cycle": "Class cycle",
  "god-class": "God class",
  hotspot: "Hotspot",
  "layer-violation": "Layer violation",
  duplication: "Duplication",
  "endpoint-auth": "Endpoint authorization",
};
const SEVERITIES: Finding["severity"][] = ["high", "medium", "low"];

type Props = {
  findings: Finding[];
  selected: string | null;
  onSelect: (id: string | null) => void;
};

export function FindingList({ findings, selected, onSelect }: Props) {
  const [showAll, setShowAll] = useState(false);
  const [types, setTypes] = useState<Set<string>>(new Set());
  const [severities, setSeverities] = useState<Set<string>>(new Set());

  const typeCounts = useMemo(() => count(findings.map((f) => f.type)), [findings]);
  const severityCounts = useMemo(() => count(findings.map((f) => f.severity)), [findings]);
  const filtering = types.size > 0 || severities.size > 0;
  const matching = findings.filter(
    (f) => (types.size === 0 || types.has(f.type)) && (severities.size === 0 || severities.has(f.severity)),
  );
  const headline = findings.filter((f) => f.headline);
  const rest = findings.filter((f) => !f.headline);

  return (
    <aside className="findings" aria-label="Findings">
      <h2>{filtering ? `${matching.length} matching findings` : "Fix first"}</h2>
      <p className="keys muted">Press j and k to step through findings, Esc to close one.</p>

      <div className="chips filter" role="group" aria-label="Filter by kind">
        {(Object.keys(TYPE_NAME) as Finding["type"][])
          .filter((t) => typeCounts.get(t))
          .map((t) => (
            <button key={t} className="chip" aria-pressed={types.has(t)} onClick={() => setTypes(toggled(types, t))}>
              <TypeIcon type={t} /> {TYPE_NAME[t]} <span className="chip-count">{typeCounts.get(t)}</span>
            </button>
          ))}
      </div>
      <div className="chips filter" role="group" aria-label="Filter by severity">
        {SEVERITIES.filter((s) => severityCounts.get(s)).map((s) => (
          <button
            key={s}
            className="chip"
            aria-pressed={severities.has(s)}
            onClick={() => setSeverities(toggled(severities, s))}
          >
            <span className={`sev sev-${s}`} aria-hidden="true" /> {capitalize(s)}{" "}
            <span className="chip-count">{severityCounts.get(s)}</span>
          </button>
        ))}
        {filtering && (
          <button
            className="link-button clear"
            onClick={() => {
              setTypes(new Set());
              setSeverities(new Set());
            }}
          >
            Clear
          </button>
        )}
      </div>

      {filtering ? (
        <ol className="finding-list">
          {matching.map((f) => (
            <Item key={f.id} f={f} selected={selected === f.id} onSelect={onSelect} />
          ))}
        </ol>
      ) : (
        <>
          <ol className="finding-list">
            {headline.map((f) => (
              <Item key={f.id} f={f} selected={selected === f.id} onSelect={onSelect} />
            ))}
          </ol>
          <button className="link-button" onClick={() => setShowAll((v) => !v)} aria-expanded={showAll}>
            {showAll ? "Hide the other findings" : `Show the other ${rest.length} findings`}
          </button>
          {showAll && (
            <ol className="finding-list secondary">
              {rest.map((f) => (
                <Item key={f.id} f={f} selected={selected === f.id} onSelect={onSelect} />
              ))}
            </ol>
          )}
        </>
      )}
    </aside>
  );
}

function Item({ f, selected, onSelect }: { f: Finding; selected: boolean; onSelect: (id: string | null) => void }) {
  return (
    <li>
      <button className="finding-item" aria-pressed={selected} onClick={() => onSelect(selected ? null : f.id)}>
        <span className="rank">{f.rank}</span>
        <span className="finding-text">
          <span className="finding-title">{f.title}</span>
          <span className="finding-meta">
            <span className={`sev sev-${f.severity}`} aria-hidden="true" />
            {capitalize(f.severity)}
            <TypeIcon type={f.type} className="meta-icon" />
            {TYPE_NAME[f.type]}
          </span>
        </span>
      </button>
    </li>
  );
}

function count(values: string[]): Map<string, number> {
  const map = new Map<string, number>();
  values.forEach((v) => map.set(v, (map.get(v) ?? 0) + 1));
  return map;
}

function toggled(set: Set<string>, value: string): Set<string> {
  const next = new Set(set);
  if (next.has(value)) next.delete(value);
  else next.add(value);
  return next;
}

function capitalize(s: string) {
  return s.charAt(0).toUpperCase() + s.slice(1);
}
