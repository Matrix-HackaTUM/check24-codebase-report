import { useEffect, useState } from "react";
import { ExternalIcon } from "./Icons";
import { RichText } from "./RichText";

type Snapshot = { sha: string; date: string; files: number; loc: number; modules: number; edges: number };
type PullRequest = { number: number; title: string; html_url: string };
type Item = {
  id: string;
  kind: string;
  title: string;
  verdict: string;
  facts: string[];
  nodes: string[];
  prs?: PullRequest[];
  assessment?: {
    verdict: string;
    reason: string;
    prs: number[];
    model: string;
    unverified_numbers: string[];
    unverified_symbols?: string[];
  };
};
type Drift = {
  before: Snapshot;
  after: Snapshot;
  cutoff: string;
  architecture: Item[];
  hotspots: Item[];
  signals: Item[];
};

const VERDICT_LABEL: Record<string, string> = {
  improvement: "Improvement",
  degradation: "Degradation",
  neutral: "Neutral",
  unclear: "Unclear",
};

const fmt = new Intl.NumberFormat("en");

export function BonusView({ repo, onOpenModule }: { repo: string; onOpenModule: (id: string) => void }) {
  const [drift, setDrift] = useState<Drift | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setDrift(null);
    fetch(`data/${repo}/drift.json`)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error("No before/after comparison for this repository yet."))))
      .then(setDrift, (e: Error) => setError(e.message));
  }, [repo]);

  if (error) return <div className="bonus-view"><p className="error">{error}</p></div>;
  if (!drift) return <div className="bonus-view"><p className="muted">Loading the comparison…</p></div>;

  return (
    <div className="bonus-view">
      <header className="bonus-head">
        <h2>Before and after {drift.cutoff}</h2>
        <p className="muted">
          The same analysis on the last commit before the cutoff and on today's commit. These are signals, not proof:
          code is described as changed since the cutoff, never as written by AI. Measured verdicts follow fixed rules;
          where pull requests explain a change, an LLM weighs the change against their stated goals.
        </p>
        <div className="snapshots">
          <SnapshotCard label="Before" s={drift.before} />
          <SnapshotCard label="After" s={drift.after} compare={drift.before} />
        </div>
      </header>

      <Section title="Architecture" items={drift.architecture} onOpenModule={onOpenModule} />
      <Section title="Emerging hotspots" items={drift.hotspots} onOpenModule={onOpenModule} />
      <Section title="Change activity" items={drift.signals} onOpenModule={onOpenModule} />
    </div>
  );
}

function SnapshotCard({ label, s, compare }: { label: string; s: Snapshot; compare?: Snapshot }) {
  const rows: [string, number, number | undefined][] = [
    ["Lines of code", s.loc, compare?.loc],
    ["Files", s.files, compare?.files],
    ["Modules", s.modules, compare?.modules],
    ["Dependencies", s.edges, compare?.edges],
  ];
  return (
    <div className="snapshot">
      <h3>
        {label}: <code>{s.sha.slice(0, 7)}</code> from {s.date}
      </h3>
      <dl>
        {rows.map(([name, value, before]) => (
          <div key={name}>
            <dt>{name}</dt>
            <dd>
              {fmt.format(value)}
              {before !== undefined && before > 0 && (
                <span className={value > before ? "delta up" : "delta down"}>
                  {" "}
                  {value >= before ? "+" : ""}
                  {Math.round(((value - before) / before) * 100)}%
                </span>
              )}
            </dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

function Section({ title, items, onOpenModule }: { title: string; items: Item[]; onOpenModule: (id: string) => void }) {
  if (!items.length) return null;
  return (
    <section className="bonus-section">
      <h3>{title}</h3>
      <ol className="drift-list">
        {items.map((item) => (
          <li key={item.id} className="drift-item">
            <div className="drift-title">
              <Badge verdict={item.verdict} prefix="Measured" />
              <span>{item.title}</span>
            </div>
            <ul className="facts">
              {item.facts.map((f) => (
                <li key={f}>
                  <RichText text={f} options={{ permalinkBase: null, files: [], numbers: true }} />
                </li>
              ))}
            </ul>
            {item.kind !== "signal" && item.nodes.length > 0 && item.nodes[0].includes("/") && !item.nodes[0].includes(".") && (
              <button className="link-button" onClick={() => onOpenModule(item.nodes[0])}>
                Open {item.nodes[0]} in the graph
              </button>
            )}
            {item.assessment && (
              <blockquote className="assessment drift-assessment">
                <p>
                  <Badge verdict={item.assessment.verdict} prefix="Against the PR goals" /> {item.assessment.reason}
                </p>
                <footer>
                  Written by {item.assessment.model} at temperature 0 from the facts above and the pull requests below.
                  {item.assessment.unverified_numbers.length > 0 && (
                    <span className="check warn">
                      Numbers not found in that input: {item.assessment.unverified_numbers.join(", ")}
                    </span>
                  )}
                  {(item.assessment.unverified_symbols ?? []).length > 0 && (
                    <span className="check warn">
                      Names not found in the repository: {item.assessment.unverified_symbols!.join(", ")}
                    </span>
                  )}
                </footer>
              </blockquote>
            )}
            {item.prs && item.prs.length > 0 && (
              <ul className="pr-list">
                {item.prs.map((p) => (
                  <li key={p.number}>
                    <a href={p.html_url} target="_blank" rel="noreferrer">
                      #{p.number} {p.title} <ExternalIcon />
                    </a>
                  </li>
                ))}
              </ul>
            )}
          </li>
        ))}
      </ol>
    </section>
  );
}

function Badge({ verdict, prefix }: { verdict: string; prefix: string }) {
  return (
    <span className={`verdict verdict-${verdict}`} title={prefix}>
      {VERDICT_LABEL[verdict] ?? verdict}
    </span>
  );
}
