import { Suspense, lazy, useEffect, useMemo, useState } from "react";
import { href, navigate, Route } from "./App";
import { Evidence } from "./Evidence";
import { FindingList } from "./FindingList";
import { GraphMode, GraphView } from "./GraphView";
import { RepoData, loadRepo } from "./data";
import { ModulesTable } from "./ModulesTable";
import { ReportView } from "./ReportView";
import { BonusView } from "./BonusView";
import { BrandMark, PRODUCT } from "./Brand";
import { ChunkBoundary, loadChunk } from "./ChunkBoundary";
import { Orientation } from "./Orientation";

const GUIDE_KEY = "start-here-hidden";

const Treemap = lazy(loadChunk(() => import("./Treemap"), (m) => m.Treemap));
const Graph3DView = lazy(loadChunk(() => import("./Graph3DView"), (m) => m.Graph3DView));

type RepoRoute = Extract<Route, { page: "repo" }>;

const VIEW_LABEL = {
  graph: "Dependency graph",
  "3d": "3D module graph",
  treemap: "Treemap",
  modules: "Modules",
  report: "Report",
  bonus: "Before and after March 2025",
};

export function RepoPage({ route }: { route: RepoRoute }) {
  const [data, setData] = useState<RepoData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [mode, setMode] = useState<GraphMode>({ kind: "modules" });
  const [guide, setGuide] = useState(() => localStorage.getItem(GUIDE_KEY) !== "1");
  const showGuide = (on: boolean) => {
    setGuide(on);
    if (on) localStorage.removeItem(GUIDE_KEY);
    else localStorage.setItem(GUIDE_KEY, "1");
  };

  useEffect(() => {
    setData(null);
    setError(null);
    loadRepo(route.repo).then(setData, (e: Error) => setError(e.message));
  }, [route.repo]);

  const finding = useMemo(
    () => data?.findings.find((f) => f.id === route.finding) ?? null,
    [data, route.finding],
  );

  useEffect(() => {
    if (!finding) setMode((m) => (m.kind === "finding" ? { kind: "modules" } : m));
    else setMode(finding.level === "class" ? { kind: "finding" } : { kind: "modules" });
  }, [finding]);

  useEffect(() => {
    if (route.module) setMode({ kind: "module", id: route.module });
  }, [route.module]);

  const select = (id: string | null) => navigate({ ...route, finding: id, module: null });

  useEffect(() => {
    const repo = data?.meta.repo ?? route.repo;
    document.title = finding ? `${finding.rank}. ${finding.title} — ${repo}` : `${repo} — ${PRODUCT}`;
  }, [data, finding, route.repo]);

  useEffect(() => {
    if (!data) return;
    const order = data.findings.map((f) => f.id);
    const onKey = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement;
      if (e.metaKey || e.ctrlKey || e.altKey || target.closest("input, textarea, select")) return;
      const at = route.finding ? order.indexOf(route.finding) : -1;
      if (e.key === "j") select(order[Math.min(order.length - 1, at + 1)]);
      else if (e.key === "k" && at > 0) select(order[at - 1]);
      else if (e.key === "Escape" && route.finding) select(null);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  return (
    <div className="repo-page">
      <header className="topbar">
        <a className="back" href={href({ page: "overview" })} title={`${PRODUCT}: all repositories`}>
          <BrandMark size={20} />
          All repositories
        </a>
        <h1>{data?.meta.repo ?? route.repo}</h1>
        {data && (
          <span className="muted commit">
            {data.meta.url ? (
              <a href={`${data.meta.url}/commit/${data.meta.sha}`} target="_blank" rel="noreferrer">
                {data.meta.sha.slice(0, 7)}
              </a>
            ) : (
              data.meta.sha.slice(0, 7)
            )}{" "}
            from {data.meta.commit_date.slice(0, 10)}
          </span>
        )}
        <nav className="views" aria-label="View">
          <a aria-current={route.view === "graph"} href={href({ ...route, view: "graph", module: null })}>
            Dependency graph
          </a>
          <a aria-current={route.view === "3d"} href={href({ ...route, view: "3d", module: null })}>
            3D
          </a>
          <a aria-current={route.view === "treemap"} href={href({ ...route, view: "treemap", module: null })}>
            Size and change map
          </a>
          <a aria-current={route.view === "modules"} href={href({ ...route, view: "modules", module: null })}>
            Modules
          </a>
          <a aria-current={route.view === "report"} href={href({ ...route, view: "report", module: null })}>
            Report
          </a>
          <a aria-current={route.view === "bonus"} href={href({ ...route, view: "bonus", module: null })}>
            Before / after
          </a>
          {!guide && (
            <button type="button" className="start-here" onClick={() => showGuide(true)}>
              Start here
            </button>
          )}
        </nav>
      </header>

      {error && <p className="error page-error">{error}</p>}
      {!data && !error && <p className="muted page-loading">Loading {route.repo}…</p>}

      {data && (
        <div className={`workspace ${finding || (guide && data.orientation.length) ? "with-evidence" : ""}`}>
          <FindingList findings={data.findings} selected={finding?.id ?? null} onSelect={select} />
          <section className="canvas" aria-label={VIEW_LABEL[route.view]}>
            {route.view === "graph" && (
              <GraphView
                repo={route.repo}
                data={data}
                finding={finding}
                mode={mode}
                onMode={setMode}
                onSelectFinding={select}
              />
            )}
            {route.view === "3d" && (
              <ChunkBoundary>
                <Suspense fallback={<p className="muted page-loading">Loading the 3D graph…</p>}>
                  <Graph3DView
                    data={data}
                    finding={finding}
                    onOpenModule={(id) => navigate({ ...route, view: "graph", module: id, finding: null })}
                  />
                </Suspense>
              </ChunkBoundary>
            )}
            {route.view === "treemap" && (
              <ChunkBoundary>
                <Suspense fallback={<p className="muted page-loading">Loading the map…</p>}>
                  <Treemap data={data} finding={finding} />
                </Suspense>
              </ChunkBoundary>
            )}
            {route.view === "report" && <ReportView repo={route.repo} />}
            {route.view === "bonus" && (
              <BonusView
                repo={route.repo}
                onOpenModule={(id) => navigate({ ...route, view: "graph", module: id, finding: null })}
              />
            )}
            {route.view === "modules" && (
              <ModulesTable
                data={data}
                onOpen={(id) => navigate({ ...route, view: "graph", module: id, finding: null })}
              />
            )}
          </section>
          {finding && <Evidence repo={route.repo} finding={finding} data={data} onClose={() => select(null)} />}
          {!finding && guide && data.orientation.length > 0 && (
            <Orientation
              orientation={data.orientation}
              summary={data.summary}
              onOpen={(id) => navigate({ ...route, view: "graph", module: id, finding: null })}
              onClose={() => showGuide(false)}
            />
          )}
        </div>
      )}
    </div>
  );
}
