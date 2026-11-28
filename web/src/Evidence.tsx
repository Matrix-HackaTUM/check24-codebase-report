import { Finding, Location, RepoData, shortFile, span } from "./data";

type Props = { finding: Finding; data: RepoData; onClose: () => void };

export function Evidence({ finding: f, onClose }: Props) {
  return (
    <aside className="evidence" aria-label="Evidence">
      <div className="evidence-head">
        <p className={`evidence-sev sev-text-${f.severity}`}>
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
          <li key={fact}>{fact}</li>
        ))}
      </ul>

      {f.llm_assessment && (
        <>
          <h3>Assessment</h3>
          <blockquote className="assessment">
            <p>{f.llm_assessment}</p>
            {f.llm_unverified_numbers && f.llm_unverified_numbers.length > 0 && (
              <p className="unverified">
                Contains numbers not found in the measured facts or the code shown to the model:{" "}
                {f.llm_unverified_numbers.join(", ")}
              </p>
            )}
            <footer>
              Written by {f.llm_model ?? "an LLM"} from the facts above and the cited lines. Numbers and cited
              lines are checked against that input.
              {f.llm_dropped_citations ? ` ${f.llm_dropped_citations} citation(s) outside the shown code were removed.` : ""}
            </footer>
          </blockquote>
          {f.llm_citations && f.llm_citations.length > 0 && <Links title="Cited" items={f.llm_citations} />}
        </>
      )}

      {f.locations.length > 0 && <Links title="Code" items={f.locations} />}
    </aside>
  );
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
                {shortFile(loc.file)}:{span(loc)}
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
