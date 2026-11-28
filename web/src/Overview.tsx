import { useEffect, useState } from "react";
import { href } from "./App";
import { IndexEntry, loadIndex } from "./data";
import { Matrix } from "./home/Matrix";
import { Portraits } from "./home/Portraits";
import { Triage } from "./home/Triage";

const fmt = new Intl.NumberFormat("en");

const VARIANTS = [
  { key: "current", label: "Current" },
  { key: "triage", label: "Triage" },
  { key: "portraits", label: "Portraits" },
  { key: "matrix", label: "Matrix" },
] as const;
type Variant = (typeof VARIANTS)[number]["key"];

function variantFromHash(): Variant {
  const value = new URLSearchParams(window.location.hash.split("?")[1] ?? "").get("v");
  return VARIANTS.some((v) => v.key === value) ? (value as Variant) : "current";
}

export function Overview() {
  const [repos, setRepos] = useState<IndexEntry[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [variant, setVariant] = useState<Variant>(variantFromHash);

  useEffect(() => {
    document.title = "Where to start fixing — codebase reports";
    loadIndex().then(setRepos, (e: Error) => setError(e.message));
    const onHash = () => setVariant(variantFromHash());
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  const switcher = (
    <nav className="variant-switch" aria-label="Home page design">
      {VARIANTS.map((v) => (
        <a key={v.key} href={v.key === "current" ? "#/" : `#/?v=${v.key}`} aria-current={v.key === variant}>
          {v.label}
        </a>
      ))}
    </nav>
  );

  if (error) return <main className="overview"><p className="error">{error}</p></main>;
  if (!repos) return <main className="overview"><p className="muted">Loading repositories…</p></main>;
  if (variant === "triage") return <>{switcher}<Triage repos={repos} /></>;
  if (variant === "portraits") return <>{switcher}<Portraits repos={repos} /></>;
  if (variant === "matrix") return <>{switcher}<Matrix repos={repos} /></>;

  return (
    <>
    {switcher}
    <main className="overview">
      <header className="overview-head">
        <h1>Where to start fixing</h1>
        <p>
          Three large codebases, measured from their dependency graph and git history. Each report opens with the
          ten findings to fix first, every one traced to the classes and lines behind it.
        </p>
      </header>

      {error && <p className="error">{error}</p>}
      {!repos && !error && <p className="muted">Loading repositories…</p>}

      {repos && (
        <ol className="repo-list">
          {repos.map((r) => (
            <li key={r.name}>
              <a className="repo-row" href={href({ page: "repo", repo: r.name, view: "graph", finding: null })}>
                <div className="repo-name">
                  <h2>{r.repo}</h2>
                  <p className="muted">
                    {fmt.format(r.stats.loc)} lines in {fmt.format(r.stats.files)} files, {r.stats.modules} modules,
                    commit {r.sha.slice(0, 7)} from {r.commit_date.slice(0, 10)}
                  </p>
                </div>
                <div className="repo-count">
                  <strong>{r.high}</strong>
                  <span>high-severity of {r.findings} findings</span>
                </div>
                <ul className="repo-top">
                  {r.top.map((t) => (
                    <li key={t.rank}>
                      <span className={`sev sev-${t.severity}`} aria-label={`${t.severity} severity`} />
                      {t.title}
                    </li>
                  ))}
                </ul>
              </a>
            </li>
          ))}
        </ol>
      )}

      {repos && repos.length > 1 && <Compare repos={repos} />}

      <footer className="overview-foot muted">
        Facts come from tree-sitter parsing, scc and one git log pass per repository. An LLM writes only the short
        assessments on the top ten, from those facts and at most 60 lines of code. Rerunning gives the same report.
      </footer>
    </main>
    </>
  );
}

function usageText(r: IndexEntry): string {
  const u = r.llm_usage;
  if (!u) return "none";
  const tokens = fmt.format(u.prompt_tokens + u.completion_tokens);
  return tokens + " in " + u.requests + " requests (US$" + u.cost_usd.toFixed(3) + ")";
}

export function Compare({ repos }: { repos: IndexEntry[] }) {
  const rows: [string, (r: IndexEntry) => string][] = [
    ["Largest class cycle", (r) => `${fmt.format(r.signals.largest_class_cycle)} classes`],
    ["Class cycles", (r) => fmt.format(r.signals.class_cycles)],
    ["God classes", (r) => fmt.format(r.signals.god_classes)],
    [
      "Duplicated code",
      (r) =>
        r.signals.duplication_share == null
          ? "not measured"
          : `${(r.signals.duplication_share * 100).toFixed(1)}% (${fmt.format(r.signals.duplicated_lines ?? 0)} lines)`,
    ],
    [
      "Documented public methods",
      (r) =>
        r.signals.core_doc_coverage == null
          ? "not measured"
          : `${Math.round(r.signals.core_doc_coverage * 100)}% in the ${fmt.format(r.signals.core_classes ?? 0)} most-used classes`,
    ],
    [
      "Endpoint authorization",
      (r) => {
        const s = r.signals.endpoint_security;
        if (!s || !s.endpoints) return "no endpoints found";
        if (s.convention === "code") return `checked in code (${fmt.format(s.endpoints)} endpoints, no annotations)`;
        return `${fmt.format(s.annotated)} of ${fmt.format(s.endpoints)} declared, ${fmt.format(s.undeclared)} without`;
      },
    ],
    ["Most changed large file", (r) => r.signals.hottest ?? "none"],
    [
      "Commits naming an AI tool",
      (r) => `${fmt.format(r.signals.ai_commits)} of ${fmt.format(r.signals.commits)}`,
    ],
    ["First agent instruction file", (r) => r.signals.first_agent_file ?? "none"],
    ["LLM tokens for the analysis", (r) => usageText(r)],
  ];
  return (
    <section className="compare" aria-labelledby="compare-title">
      <h2 id="compare-title">Side by side</h2>
      <div className="compare-scroll">
        <table>
          <thead>
            <tr>
              <td />
              {repos.map((r) => (
                <th key={r.name} scope="col">
                  {r.repo}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map(([label, value]) => (
              <tr key={label}>
                <th scope="row">{label}</th>
                {repos.map((r) => (
                  <td key={r.name}>{value(r)}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
