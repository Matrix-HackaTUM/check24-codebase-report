import { useEffect, useState } from "react";
import { FunctionInfo, Meta, loadFunctions } from "./data";
import { ExternalIcon } from "./Icons";

const SHOWN = 8;
const COMPLEX = 10;

type Props = { repo: string; file: string; meta: Meta };

export function FunctionList({ repo, file, meta }: Props) {
  const [functions, setFunctions] = useState<FunctionInfo[] | null>(null);
  const [order, setOrder] = useState<"complexity" | "position">("complexity");
  const [all, setAll] = useState(false);

  useEffect(() => {
    setFunctions(null);
    setAll(false);
    loadFunctions(repo).then((map) => setFunctions(map[file] ?? []), () => setFunctions([]));
  }, [repo, file]);

  if (!functions) return <p className="muted functions-loading">Loading functions…</p>;
  if (!functions.length) return null;

  const sorted = [...functions].sort((a, b) =>
    order === "complexity"
      ? b.complexity - a.complexity || a.start_line - b.start_line
      : a.start_line - b.start_line,
  );
  const shown = all ? sorted : sorted.slice(0, SHOWN);

  return (
    <div className="functions">
      <div className="functions-head">
        <h4>{functions.length} functions</h4>
        <div className="chips" role="group" aria-label="Order functions">
          <button className="chip" aria-pressed={order === "complexity"} onClick={() => setOrder("complexity")}>
            Most complex
          </button>
          <button className="chip" aria-pressed={order === "position"} onClick={() => setOrder("position")}>
            In file order
          </button>
        </div>
      </div>
      <ol className="function-list">
        {shown.map((fn) => {
          const link = meta.permalink_base
            ? `${meta.permalink_base}${file}#L${fn.start_line}-L${fn.end_line}`
            : null;
          const lines = fn.end_line - fn.start_line + 1;
          return (
            <li key={`${fn.name}:${fn.start_line}`}>
              <span className={fn.complexity >= COMPLEX ? "cc high" : "cc"} title="Cyclomatic complexity">
                {fn.complexity}
              </span>
              <span className="fn-main">
                {link ? (
                  <a href={link} target="_blank" rel="noreferrer">
                    <code>{fn.name}</code> <ExternalIcon />
                  </a>
                ) : (
                  <code>{fn.name}</code>
                )}
                <span className="muted fn-meta">
                  {" "}
                  lines {fn.start_line}–{fn.end_line} ({lines}){fn.public ? "" : ", private"}
                  {fn.static ? ", static" : ""}
                  {fn.fields.length ? `, uses ${fn.fields.join(", ")}` : ""}
                </span>
              </span>
            </li>
          );
        })}
      </ol>
      {functions.length > SHOWN && (
        <button className="link-button" onClick={() => setAll((v) => !v)}>
          {all ? "Show fewer" : `Show all ${functions.length}`}
        </button>
      )}
    </div>
  );
}
