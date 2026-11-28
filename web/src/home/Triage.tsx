import { useState } from "react";
import { Finding, FindingBrief, IndexEntry } from "../data";
import { ExternalIcon, TypeIcon } from "../Icons";
import { BrandBar } from "../Brand";
import { LlmTag } from "../LlmChecks";
import { Matrix } from "./Matrix";
import { compact, findingHref, fmt, headline, repoHref, SEVERITY_WORD, TYPE_WORD } from "./shared";

export function Triage({ repos }: { repos: IndexEntry[] }) {
  return (
    <main className="triage">
      <BrandBar />
      <header className="triage-head">
        <h1>Where to start fixing</h1>
        <p>
          The one change that would help each codebase most, then the next nine. Every finding opens on the graph and
          the lines of code behind it.
        </p>
      </header>

      {repos.map((r) => {
        const list = headline(r);
        const [first, ...rest] = list;
        return (
          <section key={r.name} className="triage-band" aria-labelledby={`triage-${r.name}`}>
            <div className="triage-repo">
              <h2 id={`triage-${r.name}`}>
                <a href={repoHref(r)}>{r.repo}</a>
              </h2>
              <p className="muted">
                {compact(r.stats.loc)} lines in {fmt.format(r.stats.files)} files, {r.stats.modules} modules
              </p>
              <p className="muted">
                Commit{" "}
                {r.url ? (
                  <a href={`${r.url}/commit/${r.sha}`} target="_blank" rel="noreferrer">
                    {r.sha.slice(0, 7)}
                    <ExternalIcon />
                  </a>
                ) : (
                  r.sha.slice(0, 7)
                )}{" "}
                from {r.commit_date.slice(0, 10)}
              </p>
              {r.url && (
                <p className="triage-source">
                  <a href={r.url} target="_blank" rel="noreferrer">
                    {r.url.replace(/^https?:\/\//, "")}
                    <ExternalIcon />
                  </a>
                </p>
              )}
            </div>

            <div className="triage-first">
              {first && (
                <>
                  <p className="triage-kicker">
                    Fix first: {TYPE_WORD[first.type ?? ""] ?? "Finding"}, {SEVERITY_WORD[first.severity].toLowerCase()} severity
                  </p>
                  <a className="triage-title" href={findingHref(r, first)}>
                    {first.title}
                  </a>
                </>
              )}
              <ol className="triage-next" start={2}>
                {rest.slice(0, 3).map((f) => (
                  <li key={f.rank}>
                    <span className={`sev sev-${f.severity}`} aria-hidden="true" />
                    <a href={findingHref(r, f)}>{f.title}</a>
                  </li>
                ))}
              </ol>
              {r.summary && <Summary id={`summary-${r.name}`} text={r.summary} />}
            </div>

            <div className="triage-strip">
              <p className="tally-title">The ten to fix first</p>
              <ul className="tally">
                {byType(list).map(([type, items]) => (
                  <li key={type}>
                    <TypeIcon type={type as Finding["type"]} className="tally-icon" />
                    <span className="tally-name">{plural(TYPE_WORD[type] ?? type, items.length)}</span>
                    <span className="tally-dots">
                      {items.map((f) => (
                        <a
                          key={f.rank}
                          href={findingHref(r, f)}
                          className={`tally-dot sev-${f.severity}`}
                          title={`${f.rank}. ${f.title}`}
                          aria-label={`${f.rank}. ${SEVERITY_WORD[f.severity]}: ${f.title}`}
                        />
                      ))}
                    </span>
                  </li>
                ))}
              </ul>
              <p className="tally-total">
                <strong>{r.high}</strong> high-severity of {r.findings} findings
              </p>
              <a className="triage-open" href={repoHref(r, "report")}>
                Open the full report
              </a>
            </div>
          </section>
        );
      })}

      <Matrix repos={repos} />

    </main>
  );
}

function byType(list: FindingBrief[]): [string, FindingBrief[]][] {
  const groups = new Map<string, FindingBrief[]>();
  list.forEach((f) => f.type && groups.set(f.type, [...(groups.get(f.type) ?? []), f]));
  return [...groups.entries()];
}

function plural(word: string, n: number): string {
  if (n === 1) return word;
  return word.endsWith("ss") ? `${word}es` : `${word}s`;
}

function Summary({ id, text }: { id: string; text: string }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="triage-summary">
      <p id={id} className={open ? "" : "clamped"}>
        <LlmTag /> {text}
      </p>
      <button type="button" className="link-button" aria-expanded={open} aria-controls={id} onClick={() => setOpen(!open)}>
        {open ? "Show less" : "Read the summary"}
      </button>
    </div>
  );
}
