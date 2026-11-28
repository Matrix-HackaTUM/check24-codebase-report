import { Finding, Location, RepoData, shortFile, span } from "./data";
import { ExternalIcon, TypeIcon } from "./Icons";
import { RichText } from "./RichText";

type Props = { finding: Finding; data: RepoData; onClose: () => void };

export function Evidence({ finding: f, data, onClose }: Props) {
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
          <h3>Assessment</h3>
          <blockquote className="assessment">
            <p>
              <RichText text={f.llm_assessment} options={{ permalinkBase: base, files }} />
            </p>
            <footer>
              Written by {f.llm_model ?? "an LLM"} at temperature 0 from the facts above and the code it was shown.
              <span
                className={
                  f.llm_unverified_numbers?.length || f.llm_unverified_symbols?.length || f.llm_dropped_citations
                    ? "check warn"
                    : "check"
                }
              >
                {checkSummary(f)}
              </span>
            </footer>
          </blockquote>
          {f.llm_citations && f.llm_citations.length > 0 && <Links title="Cited" items={f.llm_citations} />}
        </>
      )}

      {f.locations.length > 0 && <Links title="Code" items={f.locations} />}
    </aside>
  );
}

function checkSummary(f: Finding): string {
  const cited = f.llm_citations?.length ?? 0;
  const dropped = f.llm_dropped_citations ?? 0;
  const checked = f.llm_numbers_checked ?? 0;
  const unverified = f.llm_unverified_numbers ?? [];
  const parts = [`${cited} cited ${cited === 1 ? "line range exists" : "line ranges exist"} in that code`];
  if (dropped) parts.push(`${dropped} citation${dropped === 1 ? "" : "s"} outside it removed`);
  const symbols = f.llm_symbols_checked ?? 0;
  const badSymbols = f.llm_unverified_symbols ?? [];
  if (badSymbols.length) parts.push(`${badSymbols.length} of ${symbols} names not found in the repository: ${badSymbols.join(", ")}`);
  else if (symbols) parts.push(symbols === 1 ? "the named class exists" : `all ${symbols} named classes and members exist`);
  if (!checked) parts.push("no numbers to check");
  else if (unverified.length)
    parts.push(`${unverified.length} of ${checked} numbers not found in the facts: ${unverified.join(", ")}`);
  else parts.push(checked === 1 ? "1 number, found in the facts or code" : `all ${checked} numbers found in the facts or code`);
  return `Checked: ${parts.join("; ")}.`;
}

function Links({ title, items }: { title: string; items: Location[] }) {
  return (
    <>
      <h3>{title}</h3>
      <ul className="code-links">
        {items.map((loc) => (
          <li key={`${loc.file}:${loc.start_line}-${loc.end_line}`}>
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
          </li>
        ))}
      </ul>
    </>
  );
}
