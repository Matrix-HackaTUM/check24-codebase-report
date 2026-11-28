import { OrientationLang, OrientationModule, PRECISION_NOTE, Summary } from "./data";
import { RichText } from "./RichText";

const KNOWN_NAMES: Record<string, string> = { java: "Java", ts: "TypeScript" };
const fmt = new Intl.NumberFormat("en");

type Props = {
  orientation: OrientationLang[];
  summary: Summary | null;
  onOpen: (id: string) => void;
  onClose: () => void;
};

export function Orientation({ orientation, summary, onOpen, onClose }: Props) {
  return (
    <aside className="evidence orientation" aria-label="Start here">
      <div className="evidence-head">
        <h2>Start here</h2>
        <button className="close" onClick={onClose} aria-label="Hide the start here panel">
          Hide
        </button>
      </div>
      {summary?.text && (
        <section className="orientation-summary">
          <h3>In short</h3>
          <p>
            <RichText text={summary.text} options={{ permalinkBase: null, files: [], numbers: true }} />
          </p>
          <p className="muted check-note">
            Written by {summary.model} from the measured facts;{" "}
            {summary.unverified_numbers.length + summary.unverified_symbols.length
              ? `not found in the facts: ${[...summary.unverified_numbers, ...summary.unverified_symbols].join(", ")}`
              : `${summary.numbers_checked} numbers and ${summary.symbols_checked} names checked`}
            .
          </p>
        </section>
      )}
      <p className="muted intro">
        Read the core modules first: almost everything else depends on them. Then the largest feature modules. The
        findings on the left are what to fix first. Click a module to open its classes.
      </p>
      {orientation.map((o) => (
        <section key={o.lang}>
          <h3>
            {o.name ?? KNOWN_NAMES[o.lang] ?? o.lang}: {o.modules} modules, {fmt.format(o.loc)} lines
          </h3>
          {o.precision && o.precision !== "precise" && <p className="muted intro">{PRECISION_NOTE[o.precision]}</p>}
          {o.core.length > 0 && (
            <ModuleList title="Core" items={o.core} onOpen={onOpen} note={(m) => `used by ${m.fan_in} modules`} />
          )}
          {o.largest.length > 0 && (
            <ModuleList
              title="Largest"
              items={o.largest}
              onOpen={onOpen}
              note={(m) => `${fmt.format(m.loc ?? 0)} lines`}
            />
          )}
          {o.endpoints.length > 0 && (
            <p className="orientation-line">
              <span className="label">Web API</span>
              {o.endpoints.map((m, i) => (
                <span key={m.id}>
                  {i > 0 && ", "}
                  <ModuleLink id={m.id} onOpen={onOpen} /> ({m.endpoints} endpoints)
                </span>
              ))}
            </p>
          )}
          {o.busiest.length > 0 && (
            <p className="orientation-line">
              <span className="label">Most changed last year</span>
              {o.busiest.map((m, i) => (
                <span key={m.id}>
                  {i > 0 && ", "}
                  <ModuleLink id={m.id} onOpen={onOpen} /> ({fmt.format(m.churn ?? 0)} file changes)
                </span>
              ))}
            </p>
          )}
          {o.links.length > 0 && (
            <p className="orientation-line">
              <span className="label">Strongest connections</span>
              {o.links.map((e, i) => (
                <span key={`${e.source}>${e.target}`}>
                  {i > 0 && ", "}
                  <ModuleLink id={e.source} onOpen={onOpen} /> → <ModuleLink id={e.target} onOpen={onOpen} /> (
                  {fmt.format(e.imports)} imports)
                </span>
              ))}
            </p>
          )}
        </section>
      ))}
    </aside>
  );
}

function ModuleList({
  title,
  items,
  onOpen,
  note,
}: {
  title: string;
  items: OrientationModule[];
  onOpen: (id: string) => void;
  note: (m: OrientationModule) => string;
}) {
  return (
    <>
      <p className="orientation-line">
        <span className="label">{title}</span>
      </p>
      <ul className="orientation-modules">
        {items.map((m) => (
          <li key={m.id}>
            <ModuleLink id={m.id} onOpen={onOpen} /> <span className="muted">{note(m)}</span>
            {m.description && <span className="description">{m.description}</span>}
          </li>
        ))}
      </ul>
    </>
  );
}

function ModuleLink({ id, onOpen }: { id: string; onOpen: (id: string) => void }) {
  return (
    <button type="button" className="module-link" onClick={() => onOpen(id)}>
      {id.replace(/^[^/]+\//, "")}
    </button>
  );
}
