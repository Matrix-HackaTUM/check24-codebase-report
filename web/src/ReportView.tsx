import { ReactNode, useEffect, useState } from "react";
import { ExternalIcon } from "./Icons";
import { LlmTag } from "./LlmChecks";

export function ReportView({ repo }: { repo: string }) {
  const [text, setText] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setText(null);
    fetch(`data/${repo}/report.md`)
      .then((r) => (r.ok ? r.text() : Promise.reject(new Error(`report.md not found (${r.status})`))))
      .then(setText, (e: Error) => setError(e.message));
  }, [repo]);

  return (
    <div className="report-view">
      <div className="report-actions">
        <a href={`data/${repo}/report.md`} download={`${repo}-report.md`}>
          Download as Markdown
        </a>
      </div>
      {error && <p className="error">{error}</p>}
      {!text && !error && <p className="muted">Loading the report…</p>}
      {text && <article className="report">{renderMarkdown(text)}</article>}
    </div>
  );
}

type Block =
  | { kind: "heading"; level: number; text: string }
  | { kind: "paragraph"; text: string }
  | { kind: "list"; items: { text: string; children: string[] }[] }
  | { kind: "quote"; paragraphs: string[] }
  | { kind: "table"; header: string[]; align: string[]; rows: string[][] };

export function renderMarkdown(source: string): ReactNode[] {
  return parseBlocks(source.split("\n")).map((block, i) => renderBlock(block, i));
}

function parseBlocks(lines: string[]): Block[] {
  const blocks: Block[] = [];
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) {
      i++;
      continue;
    }
    const heading = /^(#{1,4})\s+(.*)$/.exec(line);
    if (heading) {
      blocks.push({ kind: "heading", level: heading[1].length, text: heading[2] });
      i++;
    } else if (line.startsWith("|")) {
      const rows: string[][] = [];
      while (i < lines.length && lines[i].startsWith("|")) rows.push(cells(lines[i++]));
      const align = rows[1]?.map((c) => (c.endsWith(":") ? "right" : "left")) ?? [];
      blocks.push({ kind: "table", header: rows[0], align, rows: rows.slice(2) });
    } else if (line.startsWith("- ")) {
      const items: { text: string; children: string[] }[] = [];
      while (i < lines.length && /^(- |  - )/.test(lines[i])) {
        const current = lines[i++];
        if (current.startsWith("- ")) items.push({ text: current.slice(2), children: [] });
        else items[items.length - 1]?.children.push(current.slice(4));
      }
      blocks.push({ kind: "list", items });
    } else if (line.startsWith(">")) {
      const paragraphs: string[] = [];
      let current: string[] = [];
      while (i < lines.length && lines[i].startsWith(">")) {
        const content = lines[i++].replace(/^>\s?/, "");
        if (content.trim()) current.push(content);
        else if (current.length) {
          paragraphs.push(current.join(" "));
          current = [];
        }
      }
      if (current.length) paragraphs.push(current.join(" "));
      blocks.push({ kind: "quote", paragraphs });
    } else {
      const text: string[] = [];
      while (i < lines.length && lines[i].trim() && !/^(#|\||- |>)/.test(lines[i])) text.push(lines[i++]);
      blocks.push({ kind: "paragraph", text: text.join(" ") });
    }
  }
  return blocks;
}

function cells(row: string): string[] {
  return row
    .trim()
    .replace(/^\||\|$/g, "")
    .split(/(?<!\\)\|/)
    .map((c) => c.trim().replace(/\\\|/g, "|"));
}

function renderBlock(block: Block, key: number): ReactNode {
  switch (block.kind) {
    case "heading": {
      const Tag = `h${Math.min(block.level + 1, 5)}` as "h2";
      return <Tag key={key}>{inline(block.text)}</Tag>;
    }
    case "paragraph":
      return <p key={key}>{inline(block.text)}</p>;
    case "list":
      return (
        <ul key={key}>
          {block.items.map((item, i) => (
            <li key={i}>
              {inline(item.text)}
              {item.children.length > 0 && (
                <ul>
                  {item.children.map((child, c) => (
                    <li key={c}>{inline(child)}</li>
                  ))}
                </ul>
              )}
            </li>
          ))}
        </ul>
      );
    case "quote":
      return (
        <blockquote key={key}>
          {block.paragraphs.map((p, i) => (
            <p key={i}>{inline(p)}</p>
          ))}
        </blockquote>
      );
    case "table":
      return (
        <div className="report-table" key={key}>
          <table>
            <thead>
              <tr>
                {block.header.map((h, i) => (
                  <th key={i} style={{ textAlign: block.align[i] as "left" | "right" }}>
                    {inline(h)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {block.rows.map((row, r) => (
                <tr key={r}>
                  {row.map((c, i) => (
                    <td key={i} style={{ textAlign: block.align[i] as "left" | "right" }}>
                      {inline(c)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
  }
}

const INLINE = /\[(`?)([^\]]+?)\1\]\(([^)\s]+)\)|`([^`]+)`|\*\*([^*]+)\*\*/g;

function inline(text: string): ReactNode[] {
  const out: ReactNode[] = [];
  let last = 0;
  for (const m of text.matchAll(INLINE)) {
    if (m.index! > last) out.push(withTag(text.slice(last, m.index)));
    const key = m.index!;
    if (m[3]) {
      const label = m[1] ? <code>{m[2]}</code> : m[2];
      out.push(
        <a key={key} href={m[3]} target="_blank" rel="noreferrer">
          {label}
          {m[3].startsWith("http") && <ExternalIcon />}
        </a>,
      );
    } else if (m[4]) {
      out.push(<code key={key}>{m[4]}</code>);
    } else if (m[5]) {
      out.push(<strong key={key}>{withTag(m[5])}</strong>);
    }
    last = key + m[0].length;
  }
  if (last < text.length) out.push(withTag(text.slice(last)));
  return out;
}

function withTag(text: string): ReactNode {
  const at = text.indexOf(" (LLM)");
  if (at < 0) return text;
  return (
    <>
      {text.slice(0, at)} <LlmTag />
      {text.slice(at + 6).replace(/^:/, "")}
    </>
  );
}
