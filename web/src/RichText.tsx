import { ReactNode } from "react";
import { ExternalIcon } from "./Icons";

const CODE_EXTENSIONS = "groovy|svelte|scala|swift|dart|html|java|less|sass|scss|cjs|clj|cpp|css|cxx|erl|exs|hpp|jsx|kts|lua|mjs|php|sol|tsx|vue|zig|cc|cs|ex|fs|go|hs|jl|js|kt|ml|mm|pl|py|rb|rs|ts|c|h|m|r";
const LANG_KEYS = "javascript|solidity|clojure|haskell|csharp|elixir|erlang|fsharp|groovy|kotlin|python|julia|ocaml|scala|swift|dart|java|objc|perl|ruby|rust|cpp|elm|lua|php|zig|go|ts|c|r";

const TOKEN = new RegExp(
  [
    String.raw`(?<ref>[\w./-]+\.(?:${CODE_EXTENSIONS})(?![\w])):(?<start>\d+)(?:\s*[-–]\s*(?<end>\d+))?`,
    String.raw`\x60(?<code>[^\x60]+)\x60`,
    String.raw`(?<module>\b(?:${LANG_KEYS})/[\w.()/-]*[\w)])`,
    String.raw`(?<number>(?<![\w.])\d[\d,]*(?:\.\d+)?%?(?![\w]))`,
  ].join("|"),
  "g",
);

type Options = { permalinkBase: string | null; files: string[]; numbers?: boolean };

export function RichText({ text, options }: { text: string; options: Options }) {
  return <>{format(text, options)}</>;
}

function format(text: string, options: Options): ReactNode[] {
  const out: ReactNode[] = [];
  let last = 0;
  for (const m of text.matchAll(TOKEN)) {
    const g = m.groups!;
    if (g.number && !options.numbers) continue;
    if (m.index! > last) out.push(text.slice(last, m.index));
    const key = m.index!;
    if (g.ref) out.push(codeRef(g.ref, Number(g.start), Number(g.end ?? g.start), options, key));
    else if (g.code) out.push(<code key={key}>{g.code}</code>);
    else if (g.module) out.push(<code key={key} className="module-chip">{g.module}</code>);
    else out.push(<strong key={key}>{g.number}</strong>);
    last = key + m[0].length;
  }
  if (last < text.length) out.push(text.slice(last));
  return out;
}

function codeRef(path: string, start: number, end: number, options: Options, key: number): ReactNode {
  const file = path.includes("/") ? path : options.files.find((f) => f.endsWith("/" + path)) ?? null;
  const name = path.split("/").pop();
  const lines = start === end ? `${start}` : `${start}–${end}`;
  const label = <code>{`${name}:${lines}`}</code>;
  if (!file || !options.permalinkBase) return <span key={key} title={path}>{label}</span>;
  const anchor = start === end ? `#L${start}` : `#L${start}-L${end}`;
  return (
    <a key={key} className="code-ref" href={`${options.permalinkBase}${file}${anchor}`} target="_blank" rel="noreferrer" title={file}>
      {label}
      <ExternalIcon />
    </a>
  );
}
