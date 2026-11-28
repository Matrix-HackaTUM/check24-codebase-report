import { useEffect, useState } from "react";
import { Finding, Location, RepoData, Snippet, loadSnippets, locationKey, shortFile, span } from "./data";
import { ExternalIcon, TypeIcon } from "./Icons";
import { LlmChecks, LlmTag } from "./LlmChecks";
import { RichText } from "./RichText";

type Props = { repo: string; finding: Finding; data: RepoData; onClose: () => void };
type Code = Record<string, Snippet>;

const OPEN_SNIPPETS = 3;

export function Evidence({ repo, finding: f, data, onClose }: Props) {
  const [code, setCode] = useState<Code>({});
  useEffect(() => {
    let live = true;
    setCode({});
    loadSnippets(repo).then((all) => live && setCode(all[f.id] ?? {}));
    return () => {
      live = false;
    };
  }, [repo, f.id]);
  const files = [...f.locations, ...(f.llm_citations ?? [])].map((l) => l.file);
  const base = data.meta.permalink_base;
  return (
    <aside className="evidence" aria-label="Evidence">
      <div className="evidence-head">
        <p className={`evidence-sev sev-text-${f.severity}`}>
          <TypeIcon type={f.type} className="head-icon" />
          {f.severity === "high" ? "High" : f.severity === "medium" ? "Medium" : "Low"} severity, rank {f.rank}
        </p>
        <button className="close" onClick={onClose} aria-label="Close evidence">
          Close
        </button>
      </div>
      <h2>{f.title}</h2>

      <h3>Measured</h3>
      <ul className="facts">
        {f.evidence.facts.map((fact) => (
          <li key={fact}>
            <RichText text={fact} options={{ permalinkBase: base, files, numbers: true }} />
          </li>
        ))}
      </ul>

      {f.llm_assessment && (
        <>
          <h3>
            Assessment <LlmTag />
          </h3>
          <blockquote className="assessment">
            <p>
              <RichText text={f.llm_assessment} options={{ permalinkBase: base, files }} />
            </p>
            <LlmChecks
              checks={{
                citations: f.llm_citations?.length,
                dropped: f.llm_dropped_citations,
                numbersChecked: f.llm_numbers_checked,
                badNumbers: f.llm_unverified_numbers,
                namesChecked: f.llm_symbols_checked,
                badNames: f.llm_unverified_symbols,
              }}
            />
          </blockquote>
          {f.llm_citations && f.llm_citations.length > 0 && <Links title="Cited" items={f.llm_citations} code={code} />}
        </>
      )}

      {f.locations.length > 0 && <Links title="Code" items={f.locations} code={code} />}
    </aside>
  );
}

function Links({ title, items, code }: { title: string; items: Location[]; code: Code }) {
  return (
    <>
      <h3>{title}</h3>
      <ul className="code-links">
        {items.map((loc, i) => (
          <li key={locationKey(loc)}>
            {loc.permalink ? (
              <a href={loc.permalink} target="_blank" rel="noreferrer" title={loc.file}>
                {shortFile(loc.file)}:{span(loc)} <ExternalIcon />
              </a>
            ) : (
              <span title={loc.file}>
                {shortFile(loc.file)}:{span(loc)}
              </span>
            )}
            <span className="path muted">{loc.file.split("/").slice(0, -1).join("/")}</span>
            {code[locationKey(loc)] && (
              <details className="snippet" open={i < OPEN_SNIPPETS}>
                <summary>Code</summary>
                <SnippetView loc={loc} snippet={code[locationKey(loc)]} />
              </details>
            )}
          </li>
        ))}
      </ul>
    </>
  );
}

function SnippetView({ loc, snippet }: { loc: Location; snippet: Snippet }) {
  return (
    <pre aria-label={`${loc.file} lines ${span(loc)}`}>
      {snippet.lines.map((line, i) => {
        const n = snippet.from + i;
        const hit = n >= loc.start_line && n <= loc.end_line;
        return (
          <span key={n} className={hit ? "row hit" : "row"}>
            <span className="ln">{n}</span>
            {line || " "}
          </span>
        );
      })}
      {snippet.more > 0 && (
        <span className="row more">
          {snippet.more} more {snippet.more === 1 ? "line" : "lines"} in this range, open the link for all of it
        </span>
      )}
    </pre>
  );
}
