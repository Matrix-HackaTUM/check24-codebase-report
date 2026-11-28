import { useMemo, useState } from "react";
import { ModuleNode, RepoData } from "./data";
import { heat } from "./heat";

type Key = "id" | "files" | "loc" | "fan_out" | "fan_in" | "instability" | "churn" | "hotspot" | "doc_coverage" | "findings";
type Row = ModuleNode & { findings: number };

const COLUMNS: { key: Key; label: string; numeric: boolean; title?: string }[] = [
  { key: "id", label: "Module", numeric: false },
  { key: "files", label: "Files", numeric: true },
  { key: "loc", label: "Lines", numeric: true },
  { key: "fan_out", label: "Depends on", numeric: true, title: "Other modules this one imports from" },
  { key: "fan_in", label: "Used by", numeric: true, title: "Other modules that import from this one" },
  { key: "instability", label: "Instability", numeric: true, title: "Depends on / (depends on + used by): 0 stable core, 1 leaf" },
  { key: "churn", label: "Changes", numeric: true, title: "File changes in the last year, bulk commits excluded" },
  { key: "hotspot", label: "Heat", numeric: true, title: "Changes in the last year × size, as a percentile" },
  { key: "doc_coverage", label: "Documented", numeric: true, title: "Public methods with a doc comment (overrides and lifecycle hooks not counted)" },
  { key: "findings", label: "Findings", numeric: true, title: "Findings that involve this module" },
];

const LANG_NAME: Record<string, string> = { java: "Java", ts: "TypeScript" };

export function ModulesTable({ data, onOpen }: { data: RepoData; onOpen: (id: string) => void }) {
  const [sort, setSort] = useState<{ key: Key; desc: boolean }>({ key: "loc", desc: true });
  const [lang, setLang] = useState<string>("all");
  const [query, setQuery] = useState("");

  const rows = useMemo<Row[]>(() => {
    const moduleOf = new Map(data.graph.nodes.map((n) => [n.id, n.module]));
    const counts = new Map<string, number>();
    for (const f of data.findings) {
      const touched = new Set(f.level === "module" ? f.nodes : f.nodes.map((id) => moduleOf.get(id)).filter(Boolean));
      touched.forEach((m) => counts.set(m as string, (counts.get(m as string) ?? 0) + 1));
    }
    return data.graph.modules.map((m) => ({ ...m, findings: counts.get(m.id) ?? 0 }));
  }, [data]);

  const langs = useMemo(() => [...new Set(rows.map((r) => r.lang))].sort(), [rows]);

  const shown = useMemo(() => {
    const q = query.trim().toLowerCase();
    const filtered = rows.filter(
      (r) =>
        (lang === "all" || r.lang === lang) &&
        (!q || r.id.toLowerCase().includes(q) || (r.description ?? "").toLowerCase().includes(q)),
    );
    const dir = sort.desc ? -1 : 1;
    return filtered.sort((a, b) => {
      const x = a[sort.key], y = b[sort.key];
      const cmp = typeof x === "string" ? x.localeCompare(y as string) : ((x as number) ?? -1) - ((y as number) ?? -1);
      return cmp * dir || a.id.localeCompare(b.id);
    });
  }, [rows, lang, query, sort]);

  const toggle = (key: Key) =>
    setSort((s) => (s.key === key ? { key, desc: !s.desc } : { key, desc: key !== "id" }));

  return (
    <div className="modules-view">
      <div className="modules-bar">
        <input
          type="search"
          placeholder="Filter modules by name or purpose"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          aria-label="Filter modules"
        />
        <div className="chips" role="group" aria-label="Language">
          {["all", ...langs].map((l) => (
            <button key={l} className="chip" aria-pressed={lang === l} onClick={() => setLang(l)}>
              {l === "all" ? "All" : LANG_NAME[l] ?? l}
            </button>
          ))}
        </div>
        <p className="muted graph-hint">
          {shown.length} of {rows.length} modules. Click a column to sort, a row to open the module's classes in the
          graph.
        </p>
      </div>
      <div className="modules-scroll">
        <table className="modules-table">
          <thead>
            <tr>
              {COLUMNS.map((c) => (
                <th
                  key={c.key}
                  scope="col"
                  className={c.numeric ? "num" : ""}
                  aria-sort={sort.key === c.key ? (sort.desc ? "descending" : "ascending") : "none"}
                >
                  <button title={c.title} onClick={() => toggle(c.key)}>
                    {c.label}
                    {sort.key === c.key ? (sort.desc ? " ↓" : " ↑") : ""}
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {shown.map((r) => (
              <tr key={r.id} onClick={() => onOpen(r.id)} tabIndex={0} onKeyDown={(e) => e.key === "Enter" && onOpen(r.id)}>
                <td>
                  <span className="module-id">{r.id}</span>
                  {r.description && <span className="module-desc muted">{r.description}</span>}
                </td>
                <td className="num">{r.files.toLocaleString("en")}</td>
                <td className="num">{r.loc.toLocaleString("en")}</td>
                <td className="num">{r.fan_out}</td>
                <td className="num">{r.fan_in}</td>
                <td className="num">{r.instability.toFixed(2)}</td>
                <td className="num">{r.churn.toLocaleString("en")}</td>
                <td className="num">
                  <span className="heat-dot" style={{ background: heat(r.hotspot) }} title={r.hotspot.toFixed(2)} />
                </td>
                <td className="num">{r.doc_coverage == null ? "" : `${Math.round(r.doc_coverage * 100)}%`}</td>
                <td className="num">{r.findings || ""}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
