import { IndexEntry } from "../data";
import { compact, findingHref, firstOfType, fmt, repoHref } from "./shared";

type Row = {
  label: string;
  note: string;
  value: (r: IndexEntry) => number | null;
  text: (r: IndexEntry, v: number) => string;
  better: "lower" | "higher" | "neutral";
  link: (r: IndexEntry) => string;
};

function leadingNumber(text: string | null): number | null {
  const match = text?.match(/^([\d,]+)/);
  return match ? Number(match[1].replace(/,/g, "")) : null;
}

function findingOr(r: IndexEntry, types: string[], fallback: "graph" | "report" | "bonus" = "report"): string {
  const f = firstOfType(r, types);
  return f ? findingHref(r, f) : repoHref(r, fallback);
}

const ROWS: Row[] = [
  {
    label: "Modules tied in one cycle",
    note: "the largest group of modules that all depend on each other",
    value: (r) => leadingNumber(r.signals.largest_module_cycle),
    text: (_, v) => `${fmt.format(v)} modules`,
    better: "lower",
    link: (r) => findingOr(r, ["module-cycle"]),
  },
  {
    label: "Classes tied in one cycle",
    note: "the largest class-level cycle",
    value: (r) => r.signals.largest_class_cycle,
    text: (_, v) => `${fmt.format(v)} classes`,
    better: "lower",
    link: (r) => findingOr(r, ["class-cycle"]),
  },
  {
    label: "God classes",
    note: "very large and used by very many others",
    value: (r) => r.signals.god_classes,
    text: (_, v) => fmt.format(v),
    better: "lower",
    link: (r) => findingOr(r, ["god-class"]),
  },
  {
    label: "Layer violations",
    note: "rules like a service depending on the web layer",
    value: (r) => r.signals.layer_violations ?? null,
    text: (_, v) => `${fmt.format(v)} rules broken`,
    better: "lower",
    link: (r) => findingOr(r, ["layer-violation"]),
  },
  {
    label: "Duplicated code",
    note: "share of lines in clones of 10+ lines",
    value: (r) => r.signals.duplication_share ?? null,
    text: (_, v) => `${(v * 100).toFixed(1)}%`,
    better: "lower",
    link: (r) => findingOr(r, ["duplication"]),
  },
  {
    label: "Documented public methods",
    note: "in the most-used classes",
    value: (r) => r.signals.core_doc_coverage ?? null,
    text: (_, v) => `${Math.round(v * 100)}%`,
    better: "higher",
    link: (r) => repoHref(r, "modules"),
  },
  {
    label: "Endpoints without declared authorization",
    note: "where the repo's own convention is annotations",
    value: (r) => {
      const s = r.signals.endpoint_security;
      return s && s.endpoints && s.convention === "annotations" ? s.undeclared : null;
    },
    text: (r, v) => `${fmt.format(v)} of ${fmt.format(r.signals.endpoint_security!.endpoints)}`,
    better: "lower",
    link: (r) => findingOr(r, ["endpoint-auth"]),
  },
  {
    label: "Worse since March 2025",
    note: "drift items judged a degradation, before vs now",
    value: (r) => r.drift?.degradation ?? null,
    text: (r, v) => `${v} worse, ${r.drift!.improvement} better`,
    better: "lower",
    link: (r) => repoHref(r, "bonus"),
  },
  {
    label: "Commits naming an AI tool",
    note: "context, not a score: a lower bound from commit metadata",
    value: (r) => (r.signals.commits ? r.signals.ai_commits / r.signals.commits : null),
    text: (r, v) => `${fmt.format(r.signals.ai_commits)} of ${fmt.format(r.signals.commits)} (${(v * 100).toFixed(1)}%)`,
    better: "neutral",
    link: (r) => repoHref(r, "bonus"),
  },
];

export function Matrix({ repos }: { repos: IndexEntry[] }) {
  return (
    <section className="matrix" aria-labelledby="matrix-title">
      <header className="matrix-head">
        <h2 id="matrix-title">How the repositories compare</h2>
        <p>
          The same measurements for every repository. Each bar is scaled to the largest value in its row, and red
          with the word worst marks the repository that does worst on that row: the highest value, or the lowest
          for documentation. Every value opens its evidence.
        </p>
      </header>

      <div className="matrix-scroll">
        <table className="matrix-table">
          <thead>
            <tr>
              <td />
              {repos.map((r) => (
                <th key={r.name} scope="col">
                  <a href={repoHref(r)}>{r.repo}</a>
                  <span className="muted">
                    {compact(r.stats.loc)} lines, <strong>{r.high}</strong> high-severity findings
                  </span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {ROWS.map((row) => {
              const values = repos.map((r) => row.value(r));
              const present = values.filter((v): v is number => v != null);
              const max = Math.max(...present, 0);
              const worst = present.length > 1 && row.better !== "neutral"
                ? row.better === "lower" ? Math.max(...present) : Math.min(...present)
                : null;
              const tied = present.filter((v) => v === worst).length > 1;
              return (
                <tr key={row.label}>
                  <th scope="row">
                    {row.label}
                    <span className="muted">{row.note}</span>
                  </th>
                  {repos.map((r, i) => {
                    const v = values[i];
                    if (v == null) {
                      return (
                        <td key={r.name} className="matrix-empty muted" data-repo={r.repo}>
                          not measured
                        </td>
                      );
                    }
                    const isWorst = !tied && v === worst;
                    return (
                      <td key={r.name} data-repo={r.repo}>
                        <a href={row.link(r)} className={isWorst ? "matrix-cell worst" : "matrix-cell"}>
                          <span className="matrix-value">
                            {row.text(r, v)}
                            {isWorst && <span className="matrix-worst">worst</span>}
                          </span>
                          <span className="matrix-mark" aria-hidden="true">
                            <span style={{ width: `${max ? Math.max(2, (v / max) * 100) : 0}%` }} />
                          </span>
                        </a>
                      </td>
                    );
                  })}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

    </section>
  );
}
