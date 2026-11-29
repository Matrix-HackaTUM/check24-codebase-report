import ForceGraph3D, { ForceGraph3DInstance } from "3d-force-graph";
import { useEffect, useMemo, useRef } from "react";
import { FullscreenButton, useFullscreen } from "./Fullscreen";
import { Finding, RepoData, langName } from "./data";
import { CYCLE, HEAT_LEGEND, heat } from "./heat";

const CUT = "#C23B22";
const LINK = "#8A9AA2";
const BACKGROUND = "#F3F5F4";
const LAYOUT_TICKS = 300;
const GRAVITY = 0.08;

type Props = { data: RepoData; finding: Finding | null; onOpenModule: (id: string) => void };

type Node3D = { id: string; loc: number; color: string; label: string };
type Link3D = { source: string; target: string; weight: number; kind: "cut" | "cycle" | "plain" };

type Body = { x?: number; y?: number; z?: number; vx?: number; vy?: number; vz?: number };

function gravity() {
  let bodies: Body[] = [];
  const force = (alpha: number) => {
    for (const b of bodies) {
      b.vx = (b.vx ?? 0) - (b.x ?? 0) * GRAVITY * alpha;
      b.vy = (b.vy ?? 0) - (b.y ?? 0) * GRAVITY * alpha;
      b.vz = (b.vz ?? 0) - (b.z ?? 0) * GRAVITY * alpha;
    }
  };
  force.initialize = (nodes: Body[]) => {
    bodies = nodes;
  };
  return force;
}

const escape = (s: string) =>
  s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);

function marked(data: RepoData, finding: Finding | null) {
  if (!finding) return { modules: new Set<string>(), cuts: new Set<string>() };
  const cuts = new Set<string>();
  (finding.evidence.metrics as { cuts?: { from: string; to: string }[] }).cuts?.forEach((c) =>
    cuts.add(`${c.from}>${c.to}`),
  );
  if (finding.level === "module") return { modules: new Set(finding.nodes), cuts };
  const moduleOf = new Map(data.graph.nodes.map((n) => [n.id, n.module]));
  return { modules: new Set(finding.nodes.map((id) => moduleOf.get(id)).filter((m): m is string => !!m)), cuts };
}

function build(data: RepoData, finding: Finding | null) {
  const { modules, cuts } = marked(data, finding);
  const focused = modules.size > 0;
  const linked = new Set(
    data.graph.module_edges.filter((e) => e.source !== e.target).flatMap((e) => [e.source, e.target]),
  );
  const nodes: Node3D[] = data.graph.modules
    .filter((m) => linked.has(m.id))
    .sort((a, b) => a.id.localeCompare(b.id))
    .map((m) => ({
      id: m.id,
      loc: m.loc,
      color: modules.has(m.id) ? CYCLE : heat(m.hotspot),
      label:
        `<strong>${escape(m.id)}</strong> (${escape(langName(data.graph, m.lang))})` +
        (m.description ? `<br/>${escape(m.description)}` : "") +
        `<br/>${m.loc.toLocaleString("en")} lines, used by ${m.fan_in}, uses ${m.fan_out}`,
    }));
  const known = new Set(nodes.map((n) => n.id));
  const links: Link3D[] = data.graph.module_edges
    .filter((e) => known.has(e.source) && known.has(e.target) && e.source !== e.target)
    .sort((a, b) => a.source.localeCompare(b.source) || a.target.localeCompare(b.target))
    .map((e) => ({
      source: e.source,
      target: e.target,
      weight: e.weight,
      kind: cuts.has(`${e.source}>${e.target}`)
        ? "cut"
        : modules.has(e.source) && modules.has(e.target)
          ? "cycle"
          : "plain",
    }));
  return { nodes, links, focused, unlinked: data.graph.modules.length - nodes.length };
}

export function Graph3DView({ data, finding, onOpenModule }: Props) {
  const el = useRef<HTMLDivElement>(null);
  const graph = useRef<ForceGraph3DInstance | null>(null);
  const screen = useFullscreen<HTMLDivElement>();
  const open = useRef(onOpenModule);
  open.current = onOpenModule;
  const model = useMemo(() => build(data, finding), [data, finding]);

  useEffect(() => {
    if (!el.current) return;
    const g = new ForceGraph3D(el.current, { controlType: "orbit" })
      .width(el.current.clientWidth)
      .height(el.current.clientHeight)
      .backgroundColor(BACKGROUND)
      .showNavInfo(false)
      .nodeRelSize(3)
      .nodeOpacity(0.95)
      .linkOpacity(0.35)
      .enableNodeDrag(false)
      .warmupTicks(LAYOUT_TICKS)
      .cooldownTicks(0)
      .d3Force("gravity", gravity())
      .onNodeClick((node) => open.current(String(node.id)));
    graph.current = g;
    const sized = new ResizeObserver(() => {
      if (!el.current) return;
      g.width(el.current.clientWidth).height(el.current.clientHeight);
    });
    sized.observe(el.current);
    return () => {
      sized.disconnect();
      g._destructor();
      graph.current = null;
    };
  }, []);

  useEffect(() => {
    const g = graph.current;
    if (!g) return;
    const { nodes, links, focused } = model;
    g.nodeVal((n) => Math.max(1, Math.sqrt((n as Node3D).loc) / 6))
      .nodeColor((n) => (n as Node3D).color)
      .nodeLabel((n) => (n as Node3D).label)
      .linkColor((l) => {
        const kind = (l as Link3D).kind;
        return kind === "cut" ? CUT : kind === "cycle" ? CYCLE : LINK;
      })
      .linkWidth((l) => {
        const kind = (l as Link3D).kind;
        return kind === "cut" ? 3 : kind === "cycle" ? 0.8 : 0;
      })
      .nodeVisibility((n) => !focused || (n as Node3D).color === CYCLE)
      .linkVisibility((l) => !focused || (l as Link3D).kind !== "plain")
      .linkDirectionalArrowLength((l) => ((l as Link3D).kind === "cut" ? 8 : 0))
      .linkDirectionalArrowColor(() => CUT)
      .linkDirectionalArrowRelPos(0.6)
      .graphData({ nodes: nodes.map((n) => ({ ...n })), links: links.map((l) => ({ ...l })) });
    let frame = 0;
    let tries = 0;
    const fitWhenPlaced = () => {
      const placed = (g.graphData().nodes[0] as { x?: number } | undefined)?.x !== undefined;
      if (placed) g.zoomToFit(0, 40, (n) => !focused || (n as Node3D).color === CYCLE);
      else if (tries++ < 120) frame = requestAnimationFrame(fitWhenPlaced);
    };
    frame = requestAnimationFrame(fitWhenPlaced);
    return () => cancelAnimationFrame(frame);
  }, [model]);

  return (
    <div className="graph3d" ref={screen.ref}>
      <div className="treemap-bar">
        <p className="graph-hint muted">
          Modules in 3D. Drag to rotate, scroll to zoom, hover for details, click a module to open its classes.
          {model.unlinked > 0 && ` ${model.unlinked} modules without dependencies are left out.`}
          {finding ? " Showing only the modules of the selected finding; red: the cheapest cut." : " Select a finding to show only its modules."}
        </p>
        <FullscreenButton on={screen.on} toggle={screen.toggle} />
      </div>
      <div ref={el} className="graph3d-canvas" />
      <div className="legend">
        <div>
          <span className="ramp" style={{ background: `linear-gradient(90deg, ${HEAT_LEGEND.join(", ")})` }} />
          Changes in the last year × size
        </div>
        <div>
          <span className="swatch-line" style={{ background: CYCLE }} />
          Selected finding
        </div>
        <div>
          <span className="swatch-line" style={{ background: CUT }} />
          Cheapest cut
        </div>
      </div>
    </div>
  );
}
