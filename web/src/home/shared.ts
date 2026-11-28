import { href, View } from "../App";
import { FindingBrief, IndexEntry } from "../data";

export const fmt = new Intl.NumberFormat("en");
const compactFmt = new Intl.NumberFormat("en", { notation: "compact", maximumFractionDigits: 0 });

export function compact(n: number): string {
  return compactFmt.format(n).toLowerCase();
}

export function repoHref(r: IndexEntry, view: View = "graph", finding: string | null = null): string {
  return href({ page: "repo", repo: r.name, view, finding });
}

export function findingHref(r: IndexEntry, f: FindingBrief): string {
  return repoHref(r, "graph", f.id ?? null);
}

export function moduleHref(r: IndexEntry, module: string): string {
  return href({ page: "repo", repo: r.name, view: "graph", finding: null, module });
}

export function headline(r: IndexEntry): FindingBrief[] {
  return r.headline ?? r.top;
}

export function firstOfType(r: IndexEntry, types: string[]): FindingBrief | undefined {
  return headline(r).find((f) => f.type && types.includes(f.type)) ?? r.top.find((f) => f.type && types.includes(f.type));
}

export const SEVERITY_WORD: Record<string, string> = { high: "High", medium: "Medium", low: "Low" };

export const TYPE_WORD: Record<string, string> = {
  "module-cycle": "Module cycle",
  "class-cycle": "Class cycle",
  "god-class": "God class",
  hotspot: "Hotspot",
  "layer-violation": "Layer violation",
  duplication: "Duplication",
  "endpoint-auth": "Endpoint authorization",
};
