import { IndexEntry } from "../data";
import { HEAT_LEGEND, heat } from "../heat";
import { compact, findingHref, fmt, headline, moduleHref, repoHref } from "./shared";

const WIDTH = 400;
const HEIGHT = 300;

type Box = { x: number; y: number; w: number; h: number };
type Item = { id: string; value: number };

export function Portraits({ repos }: { repos: IndexEntry[] }) {
  return (
    <main className="portraits">
      <header className="portraits-head">
        <h1>Three codebases, side by side</h1>
        <p>
          Each picture is one repository: every block a module, sized by its lines of code and colored by how much it
          changed in the last year. Click a block to open that module.
        </p>
        <div className="portraits-legend" aria-hidden="true">
          <span>quiet</span>
          <span className="ramp" style={{ background: `linear-gradient(90deg, ${HEAT_LEGEND.join(",")})` }} />
          <span>changed a lot</span>
        </div>
      </header>

      <div className="portraits-grid">
        {repos.map((r) => (
          <Portrait key={r.name} r={r} />
        ))}
      </div>
    </main>
  );
}

function Portrait({ r }: { r: IndexEntry }) {
  const modules = r.modules ?? [];
  const boxes = squarify(
    modules.map((m) => ({ id: m.id, value: m.loc })),
    { x: 0, y: 0, w: WIDTH, h: HEIGHT },
  );
  const byId = new Map(modules.map((m) => [m.id, m]));
  const drift = r.drift;
  const judged = drift ? drift.improvement + drift.degradation + drift.neutral + drift.unclear : 0;
  const cycle = r.signals.largest_class_cycle;
  const dup = r.signals.duplication_share;

  return (
    <article className="portrait" aria-labelledby={`portrait-${r.name}`}>
      <h2 id={`portrait-${r.name}`}>
        <a href={repoHref(r)}>{r.repo}</a>
      </h2>
      <p className="muted">
        {compact(r.stats.loc)} lines, {r.stats.modules} modules, the {modules.length} largest shown
      </p>

      <svg className="portrait-map" viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img" aria-label={`Modules of ${r.repo}`}>
        {boxes.map((b) => {
          const m = byId.get(b.id)!;
          const label = b.id.replace(/^[^/]+\//, "");
          return (
            <a key={b.id} href={moduleHref(r, b.id)}>
              <title>{`${label}: ${fmt.format(m.loc)} lines`}</title>
              <rect x={b.x + 1} y={b.y + 1} width={Math.max(0, b.w - 2)} height={Math.max(0, b.h - 2)} fill={heat(m.hotspot)} />
              {b.w > 64 && b.h > 22 && (
                <text x={b.x + 6} y={b.y + 16} className={m.hotspot > 0.93 ? "on-hot" : ""}>
                  {label.length * 6.4 > b.w - 10 ? `${label.slice(0, Math.max(3, Math.floor((b.w - 14) / 6.4)))}…` : label}
                </text>
              )}
            </a>
          );
        })}
      </svg>

      <dl className="portrait-facts">
        <div>
          <dt>High-severity findings</dt>
          <dd>
            <a href={repoHref(r)}>{r.high}</a>
            <span className="muted"> of {r.findings}</span>
          </dd>
        </div>
        <div>
          <dt>Largest class cycle</dt>
          <dd>{fmt.format(cycle)}</dd>
        </div>
        <div>
          <dt>Duplicated code</dt>
          <dd>{dup == null ? "–" : `${(dup * 100).toFixed(1)}%`}</dd>
        </div>
      </dl>

      {drift && judged > 0 && (
        <a className="portrait-drift" href={repoHref(r, "bonus")}>
          <span className="drift-label">Since {drift.cutoff.slice(0, 7)}</span>
          <span className="drift-bar" aria-hidden="true">
            <span className="better" style={{ flexGrow: drift.improvement }} />
            <span className="same" style={{ flexGrow: drift.neutral + drift.unclear }} />
            <span className="worse" style={{ flexGrow: drift.degradation }} />
          </span>
          <span className="drift-text">
            {drift.improvement} better, {drift.degradation} worse, {drift.neutral + drift.unclear} neutral
          </span>
        </a>
      )}

      <ul className="portrait-top">
        {headline(r)
          .slice(0, 3)
          .map((f) => (
            <li key={f.rank}>
              <span className={`sev sev-${f.severity}`} aria-hidden="true" />
              <a href={findingHref(r, f)}>{f.title}</a>
            </li>
          ))}
      </ul>
    </article>
  );
}

function squarify(items: Item[], box: Box): (Box & { id: string })[] {
  const total = items.reduce((s, i) => s + i.value, 0);
  if (!total) return [];
  const scale = (box.w * box.h) / total;
  const queue = [...items].sort((a, b) => b.value - a.value || a.id.localeCompare(b.id)).map((i) => ({ ...i, area: i.value * scale }));
  const out: (Box & { id: string })[] = [];
  let free = { ...box };
  while (queue.length) {
    const side = Math.min(free.w, free.h);
    const row = [queue.shift()!];
    while (queue.length && worst([...row, queue[0]], side) <= worst(row, side)) row.push(queue.shift()!);
    const area = row.reduce((s, i) => s + i.area, 0);
    if (free.w >= free.h) {
      const w = area / free.h;
      let y = free.y;
      for (const i of row) {
        const h = i.area / w;
        out.push({ id: i.id, x: free.x, y, w, h });
        y += h;
      }
      free = { x: free.x + w, y: free.y, w: free.w - w, h: free.h };
    } else {
      const h = area / free.w;
      let x = free.x;
      for (const i of row) {
        const w = i.area / h;
        out.push({ id: i.id, x, y: free.y, w, h });
        x += w;
      }
      free = { x: free.x, y: free.y + h, w: free.w, h: free.h - h };
    }
  }
  return out;
}

function worst(row: { area: number }[], side: number): number {
  const sum = row.reduce((s, i) => s + i.area, 0);
  const max = Math.max(...row.map((i) => i.area));
  const min = Math.min(...row.map((i) => i.area));
  return Math.max((side * side * max) / (sum * sum), (sum * sum) / (side * side * min));
}
