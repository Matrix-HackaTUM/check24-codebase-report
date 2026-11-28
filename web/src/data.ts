export type Location = {
  file: string;
  start_line: number;
  end_line: number;
  permalink: string | null;
};

export type Finding = {
  id: string;
  rank: number;
  type: "module-cycle" | "class-cycle" | "god-class" | "hotspot" | "layer-violation" | "duplication" | "endpoint-auth";
  level: "module" | "class";
  severity: "high" | "medium" | "low";
  title: string;
  nodes: string[];
  evidence: { facts: string[]; metrics: Record<string, unknown> };
  locations: Location[];
  llm_assessment: string | null;
  llm_citations?: Location[];
  llm_model?: string;
  llm_dropped_citations?: number;
  llm_unverified_numbers?: string[];
  llm_numbers_checked?: number;
  llm_unverified_symbols?: string[];
  llm_symbols_checked?: number;
  score: number;
  headline: boolean;
};

export type ClassNode = {
  id: string;
  label: string;
  lang: string;
  module: string;
  loc: number;
  complexity: number;
  churn: number;
  fixes?: number;
  doc?: boolean;
  documentable_methods?: number;
  documented_methods?: number;
  endpoints?: number;
  undeclared_endpoints?: number;
  commits: number;
  authors: number;
  first_commit?: string;
  companions?: string[];
  own_loc?: number;
  kind?: string;
  role?: string;
  methods?: number;
  functions?: number;
  max_complexity?: number;
  public_methods?: number;
  fields?: number;
  cohesion?: { tcc: number; dependencies?: number; narrow_dependencies?: number; lcom4: number; methods: number };
  fan_in: number;
  fan_out: number;
  instability: number;
  hotspot: number;
  start_line: number;
  end_line: number;
};

export type ModuleNode = {
  id: string;
  description?: string | null;
  lang: string;
  files: number;
  loc: number;
  churn: number;
  hotspot: number;
  fan_in: number;
  fan_out: number;
  instability: number;
  doc_coverage?: number | null;
};

export type Edge = {
  source: string;
  target: string;
  weight: number;
  line?: number;
  file?: string;
  kinds?: string[];
};

export type Precision = "precise" | "names" | "files";

export type Language = { lang: string; name: string; precision: Precision; files: number; loc: number };

export type Graph = {
  nodes: ClassNode[];
  edges: Edge[];
  modules: ModuleNode[];
  module_edges: Edge[];
  languages?: Language[];
};

const KNOWN_NAMES: Record<string, string> = { java: "Java", ts: "TypeScript" };

export function langName(graph: Graph, lang: string): string {
  return graph.languages?.find((l) => l.lang === lang)?.name ?? KNOWN_NAMES[lang] ?? lang;
}

export function langPrecision(graph: Graph, lang: string): Precision {
  return graph.languages?.find((l) => l.lang === lang)?.precision ?? "precise";
}

export const PRECISION_NOTE: Record<Precision, string> = {
  precise: "",
  names: "Dependencies are matched by unique class and function names, not by resolving imports.",
  files: "No parser for this language: sizes and change history only, no dependencies.",
};

export type Meta = {
  repo: string;
  url: string | null;
  sha: string;
  commit_date: string;
  permalink_base: string | null;
  stats: { files: number; loc: number; modules: number; edges: number };
};

export type TreemapModule = {
  module: string;
  lang: string;
  loc: number;
  hotspot: number;
  children: { file: string; label: string; loc: number; hotspot: number; churn: number }[];
};

export type FindingBrief = { id?: string; rank: number; severity: string; type?: string; title: string };

export type IndexEntry = {
  name: string;
  repo: string;
  sha: string;
  commit_date: string;
  stats: Meta["stats"];
  findings: number;
  high: number;
  top: FindingBrief[];
  headline?: FindingBrief[];
  modules?: { id: string; lang: string; loc: number; hotspot: number }[];
  drift?: { cutoff: string; improvement: number; degradation: number; neutral: number; unclear: number } | null;
  summary?: string | null;
  signals: {
    largest_module_cycle: string | null;
    largest_class_cycle: number;
    class_cycles: number;
    god_classes: number;
    hottest: string | null;
    commits: number;
    ai_commits: number;
    first_agent_file: string | null;
    layer_violations?: number;
    duplication_share?: number | null;
    duplicated_lines?: number | null;
    core_doc_coverage?: number | null;
    core_classes?: number | null;
    endpoint_security?: {
      endpoints: number;
      annotated: number;
      undeclared: number;
      annotated_share: number;
      convention: "annotations" | "code";
    } | null;
  };
  llm_usage?: { requests: number; prompt_tokens: number; completion_tokens: number; cost_usd: number } | null;
};

export type OrientationModule = {
  id: string;
  description: string;
  fan_in?: number;
  instability?: number;
  loc?: number;
  files?: number;
  churn?: number;
};

export type OrientationLang = {
  lang: string;
  name?: string;
  precision?: Precision;
  modules: number;
  files: number;
  loc: number;
  core: OrientationModule[];
  largest: OrientationModule[];
  busiest: OrientationModule[];
  links: { source: string; target: string; imports: number; files: number }[];
  endpoints: { id: string; endpoints: number }[];
};

export type Summary = {
  text: string;
  model: string;
  numbers_checked: number;
  unverified_numbers: string[];
  symbols_checked: number;
  unverified_symbols: string[];
};

export type RepoData = {
  meta: Meta;
  findings: Finding[];
  graph: Graph;
  treemap: TreemapModule[];
  orientation: OrientationLang[];
  summary: Summary | null;
};

async function load<T>(path: string): Promise<T> {
  const res = await fetch(`data/${path}`);
  if (!res.ok) throw new Error(`Could not load data/${path} (${res.status}). Run "make site-data" first.`);
  return res.json() as Promise<T>;
}

export const loadIndex = () => load<IndexEntry[]>("index.json");

const cache = new Map<string, Promise<RepoData>>();

export function loadRepo(name: string): Promise<RepoData> {
  if (!cache.has(name)) {
    cache.set(
      name,
      Promise.all([
        load<Meta>(`${name}/meta.json`),
        load<Finding[]>(`${name}/findings.json`),
        load<Graph>(`${name}/graph.json`),
        load<TreemapModule[]>(`${name}/treemap.json`),
        load<OrientationLang[]>(`${name}/orientation.json`).catch(() => []),
        load<Summary>(`${name}/summary.json`).catch(() => null),
      ]).then(([meta, findings, graph, treemap, orientation, summary]) => ({
        meta, findings, graph, treemap, orientation, summary,
      })),
    );
  }
  return cache.get(name)!;
}

export function codeLink(meta: Meta, node: ClassNode): string | null {
  if (!meta.permalink_base) return null;
  return `${meta.permalink_base}${node.id}#L${node.start_line}-L${node.end_line}`;
}

export function shortFile(path: string): string {
  return path.split("/").pop() ?? path;
}

export function span(loc: Location): string {
  return loc.start_line === loc.end_line ? `${loc.start_line}` : `${loc.start_line}–${loc.end_line}`;
}

export type FunctionInfo = {
  name: string;
  type: string | null;
  start_line: number;
  end_line: number;
  complexity: number;
  public: boolean;
  static: boolean;
  fields: string[];
  calls: string[];
};

const functionCache = new Map<string, Promise<Record<string, FunctionInfo[]>>>();

export function loadFunctions(repo: string): Promise<Record<string, FunctionInfo[]>> {
  if (!functionCache.has(repo)) functionCache.set(repo, load<Record<string, FunctionInfo[]>>(`${repo}/functions.json`));
  return functionCache.get(repo)!;
}

export type Snippet = { from: number; lines: string[]; more: number };
type Snippets = Record<string, Record<string, Snippet>>;

const snippetCache = new Map<string, Promise<Snippets>>();

export function loadSnippets(repo: string): Promise<Snippets> {
  if (!snippetCache.has(repo)) snippetCache.set(repo, load<Snippets>(`${repo}/snippets.json`).catch(() => ({})));
  return snippetCache.get(repo)!;
}

export function locationKey(loc: Location): string {
  return `${loc.file}:${loc.start_line}-${loc.end_line}`;
}
