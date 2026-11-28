import cytoscape, { Core, ElementDefinition } from "cytoscape";
import fcose from "cytoscape-fcose";
import { useEffect, useMemo, useRef, useState } from "react";
import { ClassNode, Finding, ModuleNode, RepoData, codeLink, PRECISION_NOTE, langName, langPrecision } from "./data";
import { CYCLE, HEAT_LEGEND, INK, heat } from "./heat";
import { ExternalIcon } from "./Icons";
import { FunctionList } from "./FunctionList";
import { FullscreenButton, useFullscreen } from "./Fullscreen";

cytoscape.use(fcose);

export type GraphMode = { kind: "modules" } | { kind: "module"; id: string } | { kind: "finding" };

const MAX_CLASSES = 140;
const STRONG_EDGES = 3;
const MAX_MODULE_FILES = 220;
const BANDS = 6;
const PER_ROW = 10;
const COLUMN = 120;
const ROW = 95;
const BAND_GAP = 70;
const UP = "#B5361D";
const MIN_LABEL_PX = 11;
const USES = "#2457C5";
const USED_BY = "#B07A00";
const FOCUS_MS = 350;
const INSPECTOR_SPACE = 330;
const FOCUS_PAD = 50;
const MAX_FOCUS_ZOOM = 1.6;
const MIN_CLASS_LABEL_PX = 8;
const LABEL_ALL = 60;
const NAMED = 30;
const REVEAL_ZOOM = 1;

type Props = {
  repo: string;
  data: RepoData;
  finding: Finding | null;
  mode: GraphMode;
  onMode: (m: GraphMode) => void;
  onSelectFinding: (id: string) => void;
};

type Inspected = { kind: "module"; node: ModuleNode } | { kind: "class"; node: ClassNode } | null;

export function GraphView({ repo, data, finding, mode, onMode, onSelectFinding }: Props) {
  const container = useRef<HTMLDivElement>(null);
  const cyRef = useRef<Core | null>(null);
  const [inspected, setInspected] = useState<Inspected>(null);
  const [chosenLang, setChosenLang] = useState<string | null>(null);
  const [layered, setLayered] = useState(false);
  const [focused, setFocused] = useState(false);
  const screen = useFullscreen<HTMLDivElement>();

  const index = useMemo(() => {
    const classes = new Map(data.graph.nodes.map((n) => [n.id, n]));
    const modules = new Map(data.graph.modules.map((m) => [m.id, m]));
    return { classes, modules };
  }, [data]);

  const langs = useMemo(() => {
    const loc = new Map<string, number>();
    data.graph.modules.forEach((m) => loc.set(m.lang, (loc.get(m.lang) ?? 0) + m.loc));
    return [...loc.entries()].sort((a, b) => b[1] - a[1]).map(([l]) => l);
  }, [data]);

  useEffect(() => setChosenLang(null), [finding]);

  const lang = chosenLang ?? findingLang(finding, index) ?? langs[0];

  const elements = useMemo(
    () => buildElements(data, index, finding, mode, lang, layered),
    [data, index, finding, mode, lang, layered],
  );

  useEffect(() => {
    if (!container.current) return;
    const cy = cytoscape({
      container: container.current,
      elements: elements.items,
      style: STYLE,
      layout: { name: "preset" },
      minZoom: 0.05,
      maxZoom: 3,
      wheelSensitivity: 0.25,
    });
    if (!elements.preset) cy.elements().not(".minor").layout({
      name: "fcose",
      quality: "proof",
      randomize: false,
      animate: false,
      nodeRepulsion: () => (elements.dense ? 9000 : 30000),
      idealEdgeLength: () => (elements.dense ? 90 : 150),
      edgeElasticity: () => 0.3,
      numIter: 2500,
      nodeSeparation: elements.dense ? 60 : 90,
    } as cytoscape.LayoutOptions).run();
    const focus = cy.nodes(".hl");
    const fit = () => cy.fit(focus.length && mode.kind === "modules" ? focus.closedNeighborhood() : undefined, 30);
    fit();
    const readable = () => {
      const zoom = cy.zoom();
      cy.batch(() => {
        cy.nodes(".quiet").toggleClass("named", zoom >= REVEAL_ZOOM);
        cy.nodes("[kind = 'module'], [kind = 'axis'], [kind = 'neighbor'], [kind = 'class']").forEach((n) => {
          const min = n.data("kind") === "class" ? MIN_CLASS_LABEL_PX : MIN_LABEL_PX;
          n.style("font-size", Math.max(n.data("font") as number, min / zoom));
          n.style("text-outline-width", Math.max(2, 2 / zoom));
        });
      });
    };
    readable();
    fit();
    readable();
    cy.on("zoom", readable);
    const sized = new ResizeObserver(() => cy.resize());
    sized.observe(container.current);

    let current: cytoscape.NodeSingular | null = null;
    const unfocus = () => cy.elements().removeClass("dimmed near uses used-by focused");
    const focusOn = (node: cytoscape.NodeSingular) => {
      current = node;
      const around = node.closedNeighborhood();
      cy.batch(() => {
        unfocus();
        cy.elements().not(around).addClass("dimmed");
        around.nodes().addClass("near");
        node.addClass("focused");
        node.outgoers("edge").addClass("uses");
        node.incomers("edge").addClass("used-by");
      });
      const box = around.nodes("[kind != 'neighbor']").boundingBox();
      const room = Math.max(200, cy.width() - INSPECTOR_SPACE);
      const fits = Math.min(
        (room - 2 * FOCUS_PAD) / Math.max(1, box.w),
        (cy.height() - 2 * FOCUS_PAD) / Math.max(1, box.h),
      );
      const zoom = Math.min(MAX_FOCUS_ZOOM, Math.max(fits, cy.zoom()));
      cy.animate({
        zoom,
        pan: { x: room / 2 - zoom * (box.x1 + box.w / 2), y: cy.height() / 2 - zoom * (box.y1 + box.h / 2) },
        duration: FOCUS_MS,
      });
      setFocused(true);
    };
    const clearFocus = () => {
      if (!current) return;
      current = null;
      unfocus();
      cy.animate({ fit: { eles: cy.elements(), padding: 30 }, duration: FOCUS_MS });
      setFocused(false);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") clearFocus();
    };
    window.addEventListener("keydown", onKey);

    cy.on("tap", "node", (e) => {
      const id = e.target.id() as string;
      const kind = e.target.data("kind");
      if (kind === "module") setInspected({ kind: "module", node: index.modules.get(id)! });
      else if (kind === "class") setInspected({ kind: "class", node: index.classes.get(id)! });
      else if (kind === "neighbor") onMode({ kind: "module", id: e.target.data("module") });
      if (kind === "module" || kind === "class") focusOn(e.target);
    });
    cy.on("dbltap", "node[kind = 'module']", (e) => onMode({ kind: "module", id: e.target.id() }));
    cy.on("tap", "edge[line]", (e) => {
      const base = data.meta.permalink_base;
      const file = e.target.data("file") ?? e.target.data("source");
      if (base) window.open(`${base}${file}#L${e.target.data("line")}`, "_blank", "noreferrer");
    });
    cy.on("tap", (e) => {
      if (e.target !== cy) return;
      setInspected(null);
      clearFocus();
    });
    cy.on("mouseover", "node", (e) => {
      if (current) {
        e.target.closedNeighborhood().nodes().addClass("hover");
        return;
      }
      cy.elements().addClass("faded");
      e.target.closedNeighborhood().removeClass("faded");
      e.target.connectedEdges().addClass("show");
      e.target.closedNeighborhood().nodes().addClass("hover");
    });
    cy.on("mouseout", "node", () => cy.elements().removeClass("faded show hover"));

    cyRef.current = cy;
    setInspected(null);
    setFocused(false);
    return () => {
      window.removeEventListener("keydown", onKey);
      sized.disconnect();
      cy.destroy();
    };
  }, [elements, index, mode.kind, onMode, data.meta.permalink_base]);

  useEffect(() => {
    const cy = cyRef.current;
    if (!cy) return;
    const refit = window.setTimeout(() => {
      cy.resize();
      cy.fit(undefined, 30);
    }, 120);
    return () => window.clearTimeout(refit);
  }, [screen.on]);

  const moduleName = mode.kind === "module" ? mode.id : null;

  return (
    <div className="graph" ref={screen.ref}>
      <div className="graph-bar">
        <nav aria-label="Graph level" className="crumbs">
          <button aria-current={mode.kind === "modules"} onClick={() => onMode({ kind: "modules" })}>
            All modules
          </button>
          {mode.kind === "modules" &&
            langs.length > 1 &&
            langs.map((l) => (
              <button key={l} className="lang" aria-pressed={l === lang} onClick={() => setChosenLang(l)}>
                {langName(data.graph, l)}
              </button>
            ))}
          {moduleName && <span aria-current="true">{moduleName}</span>}
          {finding?.level === "class" && (
            <button aria-current={mode.kind === "finding"} onClick={() => onMode({ kind: "finding" })}>
              Classes in finding {finding.rank}
            </button>
          )}
          <span className="layout-toggle" role="group" aria-label="Layout">
            <button aria-pressed={!layered} onClick={() => setLayered(false)}>
              Network
            </button>
            <button aria-pressed={layered} onClick={() => setLayered(true)}>
              Layers
            </button>
          </span>
        </nav>
        <FullscreenButton on={screen.on} toggle={screen.toggle} />
        <p className="graph-hint muted">{elements.hint}</p>
      </div>
      <div ref={container} className="cy" role="img" aria-label={elements.hint} />
      <Legend layered={layered} focused={focused} />
      {inspected && (
        <Inspector
          repo={repo}
          inspected={inspected}
          data={data}
          onOpen={(id) => onMode({ kind: "module", id })}
          onSelectFinding={onSelectFinding}
        />
      )}
    </div>
  );
}

function Legend({ layered, focused }: { layered: boolean; focused: boolean }) {
  return (
    <div className="legend" aria-hidden="true">
      {focused && (
        <>
          <div>
            <span className="swatch-line" style={{ background: USES }} />
            <span className="legend-text">Selected uses</span>
          </div>
          <div>
            <span className="swatch-line" style={{ background: USED_BY }} />
            <span className="legend-text">Uses the selected; click empty space or press Esc to zoom back out</span>
          </div>
        </>
      )}
      {layered && (
        <div>
          <span className="swatch-line" style={{ background: UP }} />
          <span className="legend-text">Points up: something stable depends on something less stable</span>
        </div>
      )}
      <div>
        <span className="ramp" style={{ background: `linear-gradient(90deg, ${HEAT_LEGEND.join(",")})` }} />
        <span className="legend-text">Changes in the last year × size, cool to hot</span>
      </div>
      <div>
        <span className="swatch-line" style={{ background: CYCLE }} />
        <span className="legend-text">Finding: cycle edges and affected nodes</span>
      </div>
    </div>
  );
}

type InspectorProps = {
  repo: string;
  inspected: NonNullable<Inspected>;
  data: RepoData;
  onOpen: (id: string) => void;
  onSelectFinding: (id: string) => void;
};

function Inspector({ repo, inspected, data, onOpen, onSelectFinding }: InspectorProps) {
  const id = inspected.node.id;
  const related = data.findings.filter((f) => f.nodes.includes(id));
  const findingLinks = related.length > 0 && (
    <div className="related">
      <h4>In {related.length === 1 ? "finding" : `${related.length} findings`}</h4>
      <ul>
        {related.slice(0, 5).map((f) => (
          <li key={f.id}>
            <button className="link-button" onClick={() => onSelectFinding(f.id)}>
              {f.rank}. {f.title}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
  if (inspected.kind === "module") {
    const m = inspected.node;
    return (
      <div className="inspector">
        <h3>{m.id}</h3>
        {m.description && <p className="description">{m.description}</p>}
        <dl>
          <dt>Size</dt>
          <dd>{m.loc.toLocaleString("en")} lines in {m.files} files</dd>
          <dt>Depends on</dt>
          <dd>{count(m.fan_out, "module", "modules")}</dd>
          <dt>Used by</dt>
          <dd>{count(m.fan_in, "module", "modules")}</dd>
          <dt>Commits</dt>
          <dd>{m.churn.toLocaleString("en")} file changes in the last year</dd>
        </dl>
        <button className="link-button" onClick={() => onOpen(m.id)}>
          Open its classes
        </button>
        {findingLinks}
      </div>
    );
  }
  const n = inspected.node;
  const link = codeLink(data.meta, n);
  return (
    <div className="inspector">
      <h3>{n.label}</h3>
      <p className="muted path">{n.id}</p>
      <dl>
        {n.role && n.role !== "other" && (
          <>
            <dt>Role</dt>
            <dd>
              {n.role} {n.kind && n.kind !== "class" ? `(${n.kind})` : ""}
            </dd>
          </>
        )}
        <dt>Size</dt>
        <dd>
          {n.loc.toLocaleString("en")} lines, complexity {n.complexity}
          {n.companions && n.own_loc !== undefined && (
            <span className="muted">
              {" "}
              ({n.own_loc.toLocaleString("en")} TypeScript + {(n.loc - n.own_loc).toLocaleString("en")} in{" "}
              {n.companions.map((c) => c.split("/").pop()).join(", ")})
            </span>
          )}
        </dd>
        {n.methods !== undefined && (
          <>
            <dt>Members</dt>
            <dd>
              {count(n.methods, "method", "methods")} ({n.public_methods} public), {count(n.fields ?? 0, "field", "fields")}
            </dd>
          </>
        )}
        {n.cohesion && n.cohesion.methods >= 5 && (
          <>
            <dt>Cohesion</dt>
            <dd>
              {Math.round(n.cohesion.tcc * 100)}% of method pairs share a field
              {n.cohesion.dependencies
                ? `; ${n.cohesion.narrow_dependencies} of ${n.cohesion.dependencies} dependencies serve at most 2 methods`
                : ""}
            </dd>
          </>
        )}
        <dt>Used by</dt>
        <dd>{count(n.fan_in, "class", "classes")}</dd>
        <dt>Depends on</dt>
        <dd>{count(n.fan_out, "class", "classes")}</dd>
        <dt>Commits</dt>
        <dd>
          {n.churn} in the last year
          {n.first_commit ? `, ${n.commits} since ${n.first_commit.slice(0, 4)}` : `, ${n.commits} in total`}
        </dd>
        {n.endpoints ? (
          <>
            <dt>Endpoints</dt>
            <dd>
              {n.endpoints}
              {n.undeclared_endpoints ? `, ${n.undeclared_endpoints} without declared authorization` : ""}
            </dd>
          </>
        ) : null}
        {n.documentable_methods ? (
          <>
            <dt>Documented</dt>
            <dd>
              {n.documented_methods} of {n.documentable_methods} public methods
              {n.doc ? ", class has a doc comment" : ", no class doc comment"}
            </dd>
          </>
        ) : null}
        {n.fixes ? (
          <>
            <dt>Bug fixes</dt>
            <dd>
              {n.fixes} of {n.churn} changes last year ({Math.round((n.fixes / n.churn) * 100)}%)
            </dd>
          </>
        ) : null}
        <dt>Authors</dt>
        <dd>{count(n.authors, "person", "people")} over its lifetime</dd>
      </dl>
      {link && (
        <a href={link} target="_blank" rel="noreferrer">
          Open lines {n.start_line}–{n.end_line} on GitHub <ExternalIcon />
        </a>
      )}
      {findingLinks}
      <FunctionList repo={repo} file={n.id} meta={data.meta} />
    </div>
  );
}

function count(n: number, one: string, many: string) {
  return `${n.toLocaleString("en")} ${n === 1 ? one : many}`;
}

type Index = { classes: Map<string, ClassNode>; modules: Map<string, ModuleNode> };

type Elements = { items: ElementDefinition[]; dense: boolean; hint: string; preset?: boolean };

function buildElements(
  data: RepoData,
  index: Index,
  finding: Finding | null,
  mode: GraphMode,
  lang: string,
  layered: boolean,
): Elements {
  if (mode.kind === "finding" && finding?.level === "class") {
    const classes = findingClasses(data, index, finding);
    return quiet(layered ? layer(classes, classInstability(index), "classes") : classes);
  }
  if (mode.kind === "module") {
    const classes = moduleClasses(data, index, mode.id, finding);
    return quiet(layered ? layer(classes, classInstability(index), "classes") : classes);
  }
  const map = moduleMap(data, index, finding, lang);
  if (!layered) return map;
  const layers = layer(map, (id) => index.modules.get(id)?.instability, "modules");
  const modules = map.items.filter((el) => el.data.kind === "module").length;
  return {
    ...layers,
    hint:
      `${modules} ${langName(data.graph, lang)} modules in layers by instability: leaves on top, the core they rely on at the bottom. ` +
      layers.hint,
  };
}

function quiet(view: Elements): Elements {
  const named = view.items.filter((el) => el.data.kind === "class");
  if (named.length <= LABEL_ALL) return view;
  const keep = new Set(
    [...named]
      .sort((a, b) => (b.data.weight as number) - (a.data.weight as number) || a.data.id!.localeCompare(b.data.id!))
      .slice(0, NAMED)
      .map((el) => el.data.id!),
  );
  const items = view.items.map((el) => {
    if (!named.includes(el) || keep.has(el.data.id!) || String(el.classes ?? "").includes("hl")) return el;
    return { ...el, classes: `${el.classes ?? ""} quiet`.trim() };
  });
  return {
    ...view,
    items,
    hint: `${view.hint} Names shown for the ${NAMED} most used; hover a node or zoom in for the rest.`,
  };
}

function classInstability(index: Index) {
  return (id: string) => index.classes.get(id)?.instability;
}

type Point = { x: number; y: number };

function layer(map: Elements, instabilityOf: (id: string) => number | undefined, what: string): Elements {
  const nodes = map.items.filter((el) => !el.data.source);
  const edges = map.items.filter((el) => el.data.source);
  const dependents = new Set<string>();
  edges.forEach((e) => {
    if (String(e.data.source).startsWith("neighbor:") && !String(e.data.target).startsWith("neighbor:"))
      dependents.add(String(e.data.source));
  });
  const bandOf = (el: ElementDefinition) => {
    const id = el.data.id!;
    if (el.data.kind === "neighbor") return dependents.has(id) && !edges.some((e) => e.data.target === id) ? BANDS : -1;
    return Math.round((instabilityOf(id) ?? 0.5) * (BANDS - 1));
  };
  const bands = new Map<number, ElementDefinition[]>();
  nodes.forEach((el) => bands.set(bandOf(el), [...(bands.get(bandOf(el)) ?? []), el]));
  const position = new Map<string, Point>();
  const above = new Set<string>();
  let y = 0;
  let firstRow: number | null = null;
  let lastRow = 0;
  const perRow = Math.max(PER_ROW, Math.ceil(Math.sqrt(nodes.length * 1.6)));
  for (let b = BANDS; b >= -1; b--) {
    const band = (bands.get(b) ?? []).sort(
      (p, q) => (q.data.size as number) - (p.data.size as number) || p.data.id!.localeCompare(q.data.id!),
    );
    if (!band.length) continue;
    for (let start = 0; start < band.length; start += perRow) {
      const row = centerOut(band.slice(start, start + perRow));
      row.forEach((el, i) => {
        position.set(el.data.id!, { x: (i - (row.length - 1) / 2) * COLUMN, y });
        if (i % 2) above.add(el.data.id!);
      });
      firstRow ??= y;
      lastRow = y;
      y += ROW;
    }
    y += BAND_GAP;
  }
  let up = 0;
  let compared = 0;
  const items = map.items.map((el) => {
    if (el.data.source) {
      const a = instabilityOf(String(el.data.source));
      const b = instabilityOf(String(el.data.target));
      if (a === undefined || b === undefined) return el;
      compared++;
      if (a + 0.05 >= b) return el;
      up++;
      return { ...el, classes: `${el.classes ?? ""} up`.trim() };
    }
    const label = above.has(el.data.id!) ? "layered label-top" : "layered";
    return {
      ...el,
      data: { ...el.data, label: tail(el.data.label as string) },
      position: position.get(el.data.id!) ?? el.position,
      classes: `${el.classes ?? ""} ${label}`.trim(),
    };
  });
  const x = -(perRow / 2 + 1) * COLUMN;
  items.push(
    { data: { id: "axis-top", kind: "axis", font: 13, label: "Depend on others" }, position: { x, y: firstRow ?? 0 } },
    { data: { id: "axis-bottom", kind: "axis", font: 13, label: "Used by others" }, position: { x, y: lastRow } },
  );
  const hint =
    what === "modules"
      ? `${up} of ${compared} dependencies point up (red), from a more stable module to a less stable one; those are the ones that build cycles.`
      : `${map.hint} Layered by instability: classes that depend on others on top, the ones they rely on below` +
        (nodes.some((el) => el.data.kind === "neighbor")
          ? "; tags of modules that use these classes sit above, modules they use below. "
          : ". ") +
        `${up} of ${compared} class dependencies point up (red).`;
  return { items, dense: map.dense, hint, preset: true };
}

function tail(label: string): string {
  const parts = label.split("/");
  if (parts.length < 3 || label.length <= 20) return label;
  const two = parts.slice(-2).join("/");
  return `…/${two.length <= 20 ? two : parts[parts.length - 1]}`;
}

function centerOut<T>(items: T[]): T[] {
  const out: T[] = [];
  items.forEach((item, i) => (i % 2 ? out.unshift(item) : out.push(item)));
  return out;
}

function findingLang(finding: Finding | null, index: Index): string | null {
  if (!finding) return null;
  const first = finding.nodes[0];
  return finding.level === "module" ? index.modules.get(first)?.lang ?? null : index.classes.get(first)?.lang ?? null;
}

function moduleMap(data: RepoData, index: Index, finding: Finding | null, lang: string) {
  const highlighted = new Set<string>();
  const cuts = new Set<string>();
  if (finding?.level === "module") {
    finding.nodes.forEach((m) => highlighted.add(m));
    const metrics = finding.evidence.metrics as { cuts?: { from: string; to: string }[] };
    metrics.cuts?.forEach((c) => cuts.add(`${c.from}>${c.to}`));
  } else if (finding) {
    finding.nodes.forEach((id) => {
      const n = index.classes.get(id);
      if (n) highlighted.add(n.module);
    });
  }
  const modules = data.graph.modules.filter((m) => m.lang === lang);
  const shown = new Set(modules.map((m) => m.id));
  const edges = data.graph.module_edges.filter((e) => shown.has(e.source) && shown.has(e.target));
  const strong = new Set<string>();
  const bySource = new Map<string, typeof edges>();
  edges.forEach((e) => bySource.set(e.source, [...(bySource.get(e.source) ?? []), e]));
  for (const list of bySource.values()) {
    list
      .sort((a, b) => b.weight - a.weight || a.target.localeCompare(b.target))
      .slice(0, STRONG_EDGES)
      .forEach((e) => strong.add(`${e.source}>${e.target}`));
  }

  const maxLoc = Math.max(...modules.map((m) => m.loc));
  const items: ElementDefinition[] = modules.map((m, i, all) => {
    const scale = Math.sqrt(m.loc / maxLoc);
    return {
      data: {
        id: m.id,
        kind: "module",
        label: m.id.replace(/^(java|ts)\//, ""),
        size: 16 + 64 * scale,
        weight: m.loc,
        font: Math.round(12 + 6 * scale),
        color: heat(m.hotspot),
        shape: m.lang === "java" ? "round-rectangle" : "ellipse",
      },
      position: circle(i, all.length, 600),
      classes: highlighted.size ? (highlighted.has(m.id) ? "hl" : "dim") : "",
    };
  });
  const maxWeight = Math.max(1, ...edges.map((e) => e.weight));
  for (const e of edges) {
    const key = `${e.source}>${e.target}`;
    const both = highlighted.has(e.source) && highlighted.has(e.target);
    const classes = [
      cuts.has(key) ? "cut" : highlighted.size ? (both ? "hl-edge" : "dim") : "",
      cuts.has(key) || strong.has(key) ? "" : "minor",
    ];
    items.push({
      data: { id: key, source: e.source, target: e.target, width: 0.5 + 4 * Math.sqrt(e.weight / maxWeight) },
      classes: classes.join(" ").trim(),
    });
  }
  const name = langName(data.graph, lang);
  const note = PRECISION_NOTE[langPrecision(data.graph, lang)];
  const hint = finding?.level === "module"
    ? `Violet: the ${highlighted.size} modules in this cycle; thick violet arrows are the cheapest imports to remove.`
    : `${modules.length} ${name} modules, sized by lines of code, with each module's ${STRONG_EDGES} strongest dependencies. Hover for all of them, double-click to open a module.${note ? ` ${note}` : ""}`;
  return { items, dense: false, hint };
}

function moduleClasses(data: RepoData, index: Index, moduleId: string, finding: Finding | null) {
  const inFinding = new Set(finding?.level === "class" ? finding.nodes : []);
  const files = data.graph.nodes
    .filter((n) => n.module === moduleId)
    .sort((a, b) => b.fan_in + b.loc / 50 - (a.fan_in + a.loc / 50) || a.id.localeCompare(b.id))
    .slice(0, MAX_MODULE_FILES)
    .sort((a, b) => a.id.localeCompare(b.id));
  const keep = new Set(files.map((f) => f.id));
  const items: ElementDefinition[] = files.map((n, i) => classNode(n, i, files.length, inFinding));
  const neighbors = new Map<string, number>();
  for (const e of data.graph.edges) {
    const s = keep.has(e.source), t = keep.has(e.target);
    if (s && t) items.push(edge(e.source, e.target, e.weight, "", e.line, e.file));
    else if (s || t) {
      const other = index.classes.get(s ? e.target : e.source)!;
      const key = `${s ? "out" : "in"}:${other.module}`;
      neighbors.set(key, (neighbors.get(key) ?? 0) + e.weight);
    }
  }
  const neighborModules = new Map<string, { out: number; in: number }>();
  for (const [key, w] of neighbors) {
    const [dir, mod] = [key.slice(0, key.indexOf(":")), key.slice(key.indexOf(":") + 1)];
    const entry = neighborModules.get(mod) ?? { out: 0, in: 0 };
    entry[dir as "out" | "in"] += w;
    neighborModules.set(mod, entry);
  }
  const sortedNeighbors = [...neighborModules.entries()].sort((a, b) => a[0].localeCompare(b[0]));
  sortedNeighbors.forEach(([mod, w], i) => {
    const id = `neighbor:${mod}`;
    const m = index.modules.get(mod);
    items.push({
      data: { id, kind: "neighbor", module: mod, label: mod.replace(/^(java|ts)\//, ""), size: 18, font: 10, color: heat(m?.hotspot ?? 0), shape: "tag" },
      position: circle(i, sortedNeighbors.length, 900),
      classes: "neighbor",
    });
  });
  const anchor = files[0]?.id;
  if (anchor) {
    for (const [mod, w] of sortedNeighbors) {
      if (w.out) items.push(edge(hubFor(files, data, mod, "out") ?? anchor, `neighbor:${mod}`, w.out, "external"));
      if (w.in) items.push(edge(`neighbor:${mod}`, hubFor(files, data, mod, "in") ?? anchor, w.in, "external"));
    }
  }
  const total = data.graph.nodes.filter((n) => n.module === moduleId).length;
  const hint = `${files.length} of ${total} classes in ${moduleId}${total > files.length ? " (most used and largest)" : ""}. Tags are other modules; click one to go there, or click an arrow to open its import line.`;
  return { items, dense: true, hint };
}

function hubFor(files: ClassNode[], data: RepoData, mod: string, dir: "out" | "in"): string | null {
  const local = new Set(files.map((f) => f.id));
  const count = new Map<string, number>();
  for (const e of data.graph.edges) {
    const [mine, other] = dir === "out" ? [e.source, e.target] : [e.target, e.source];
    if (local.has(mine) && !local.has(other) && moduleOf(data, other) === mod) {
      count.set(mine, (count.get(mine) ?? 0) + e.weight);
    }
  }
  let best: string | null = null;
  for (const [id, n] of count) if (best === null || n > count.get(best)! || (n === count.get(best) && id < best)) best = id;
  return best;
}

const moduleCache = new WeakMap<RepoData, Map<string, string>>();
function moduleOf(data: RepoData, id: string): string | undefined {
  if (!moduleCache.has(data)) moduleCache.set(data, new Map(data.graph.nodes.map((n) => [n.id, n.module])));
  return moduleCache.get(data)!.get(id);
}

function findingClasses(data: RepoData, index: Index, finding: Finding) {
  const metrics = finding.evidence.metrics as {
    cycle?: string[];
    sources?: string[];
    violations?: { source: string; target: string }[];
  };
  const cycle = metrics.cycle ?? [];
  const violating = new Set((metrics.violations ?? []).map((v) => `${v.source}>${v.target}`));
  let ids = finding.nodes;
  if (finding.type === "god-class" || finding.type === "hotspot") {
    ids = neighborhood(data, finding.nodes[0]);
  } else if (finding.type === "layer-violation") {
    const listed = (metrics.violations ?? []).flatMap((v) => [v.source, v.target]);
    ids = [...new Set(listed)].slice(0, MAX_CLASSES);
  } else if (ids.length > MAX_CLASSES) {
    const byUse = [...ids].sort((a, b) => (index.classes.get(b)?.fan_in ?? 0) - (index.classes.get(a)?.fan_in ?? 0) || a.localeCompare(b));
    ids = [...new Set([...cycle, ...byUse])].slice(0, MAX_CLASSES);
  }
  const keep = new Set(ids);
  const core = new Set(
    cycle.length ? cycle : finding.type === "layer-violation" ? metrics.sources ?? [] : finding.nodes.slice(0, 1),
  );
  const nodes = [...keep].sort().map((id) => index.classes.get(id)!).filter(Boolean);
  const items: ElementDefinition[] = nodes.map((n, i) => classNode(n, i, nodes.length, core));
  const cycleEdges = new Set(cycle.map((c, i) => `${c}>${cycle[(i + 1) % cycle.length]}`));
  for (const e of data.graph.edges) {
    if (keep.has(e.source) && keep.has(e.target)) {
      const key = `${e.source}>${e.target}`;
      const marked = cycleEdges.has(key) || violating.has(key);
      items.push(edge(e.source, e.target, e.weight, marked ? "cycle" : "", e.line, e.file));
    }
  }
  const total = finding.nodes.length;
  let hint: string;
  if (finding.type === "layer-violation") {
    hint = `Outlined: classes that cross the layer boundary. Violet arrows are the crossing dependencies; click one to open its import line.`;
  } else if (finding.type === "god-class" || finding.type === "hotspot") {
    hint = `${index.classes.get(finding.nodes[0])?.label}, with the classes that use it most and those it depends on.`;
  } else {
    hint = `${nodes.length} of ${total} classes in this cycle${total > nodes.length ? " (the shortest cycle plus the most used)" : ""}. Violet arrows close the shortest cycle; click any arrow to open its import line.`;
  }
  return { items, dense: true, hint };
}

function neighborhood(data: RepoData, id: string): string[] {
  const incoming = data.graph.edges.filter((e) => e.target === id).sort((a, b) => b.weight - a.weight || a.source.localeCompare(b.source));
  const outgoing = data.graph.edges.filter((e) => e.source === id).sort((a, b) => b.weight - a.weight || a.target.localeCompare(b.target));
  return [id, ...incoming.slice(0, 50).map((e) => e.source), ...outgoing.slice(0, 30).map((e) => e.target)];
}

function classNode(n: ClassNode, i: number, total: number, highlighted: Set<string>): ElementDefinition {
  return {
    data: {
      id: n.id,
      kind: "class",
      label: n.label,
      weight: n.fan_in + n.loc / 200,
      font: 11,
      size: 8 + 1.5 * Math.sqrt(n.loc),
      color: heat(n.hotspot),
      shape: n.lang === "java" ? "round-rectangle" : "ellipse",
    },
    position: circle(i, total, 400),
    classes: highlighted.has(n.id) ? "hl" : "",
  };
}

function edge(
  source: string,
  target: string,
  weight: number,
  classes: string,
  line?: number,
  file?: string,
): ElementDefinition {
  const width = Math.min(6, 0.6 + Math.log2(1 + weight));
  const extra = { ...(line ? { line } : {}), ...(file ? { file } : {}) };
  return { data: { id: `${source}>${target}`, source, target, width, ...extra }, classes };
}

function circle(i: number, n: number, r: number) {
  const a = (2 * Math.PI * i) / Math.max(1, n);
  return { x: r * Math.cos(a), y: r * Math.sin(a) };
}

const STYLE: cytoscape.StylesheetJson = [
  {
    selector: "node",
    style: {
      "background-color": "data(color)",
      width: "data(size)",
      height: "data(size)",
      shape: "data(shape)" as never,
      label: "data(label)",
      "font-family": "Atkinson Hyperlegible Next, system-ui, sans-serif",
      "font-size": "data(font)" as never,
      color: INK,
      "text-valign": "bottom",
      "text-margin-y": 4,
      "text-outline-color": "#F3F5F4",
      "text-outline-width": 2,
      "border-width": 1,
      "border-color": "#8A9A93",
    },
  },
  {
    selector: "node[kind = 'axis']",
    style: {
      "background-opacity": 0,
      "border-width": 0,
      width: 1,
      height: 1,
      "font-size": 13,
      color: "#5F6F77",
      "text-halign": "left",
      "text-valign": "center",
      events: "no",
    },
  },
  { selector: "node.quiet", style: { label: "" } },
  { selector: "node.quiet.named, node.quiet.hover, node.quiet.near", style: { label: "data(label)" } },
  { selector: "node.neighbor", style: { "background-opacity": 0.5, "border-style": "dashed", "font-size": 10 } },
  {
    selector: "edge",
    style: {
      width: "data(width)",
      "line-color": "#AFBDB7",
      "target-arrow-color": "#AFBDB7",
      "target-arrow-shape": "triangle",
      "arrow-scale": 0.7,
      "curve-style": "bezier",
      opacity: 0.45,
    },
  },
  { selector: "edge.external", style: { "line-style": "dashed", opacity: 0.3 } },
  { selector: "edge.minor", style: { display: "none" } },
  { selector: "edge.minor.show", style: { display: "element", opacity: 0.6 } },
  { selector: "node.hl", style: { "border-width": 3, "border-color": CYCLE, "font-weight": 700, "z-index": 10 } },
  { selector: "edge.hl-edge", style: { "line-color": CYCLE, "target-arrow-color": CYCLE, opacity: 0.35 } },
  {
    selector: "node.layered",
    style: { "text-wrap": "ellipsis", "text-max-width": `${2 * COLUMN - 16}px` },
  },
  { selector: "node.label-top", style: { "text-valign": "top", "text-margin-y": -4 } },
  { selector: "edge.up", style: { "line-color": UP, "target-arrow-color": UP, opacity: 0.7 } },
  { selector: "edge.cycle, edge.cut", style: { "line-color": CYCLE, "target-arrow-color": CYCLE, opacity: 1, width: 4, "z-index": 20 } },
  { selector: ".dim", style: { opacity: 0.18 } },
  { selector: ".dimmed", style: { opacity: 0.1 } },
  { selector: "node.near", style: { opacity: 1 } },
  { selector: "edge.minor.uses, edge.minor.used-by", style: { display: "element" } },
  { selector: "edge.uses", style: { "line-color": USES, "target-arrow-color": USES, opacity: 0.9, "z-index": 30 } },
  { selector: "edge.used-by", style: { "line-color": USED_BY, "target-arrow-color": USED_BY, opacity: 0.9, "z-index": 30 } },
  { selector: "node.focused", style: { "border-width": 3, "border-color": INK, "z-index": 40 } },
  { selector: ".faded", style: { opacity: 0.08 } },
  { selector: "node:selected", style: { "border-width": 3, "border-color": INK } },
];
