import math
from collections import Counter, defaultdict
from pathlib import Path

import networkx as nx

from analyzer.common import load_meta, read_json, write_json
from analyzer.security import MUTATING

HEADLINE = 10
HEADLINE_QUOTA = {"module-cycle": 2, "class-cycle": 3, "god-class": 3, "hotspot": 3, "layer-violation": 2,
                  "duplication": 1, "endpoint-auth": 1}
MAX_ENDPOINTS_LISTED = 6
MIN_CLONE_LINES = 20
MAX_CLONE_FINDINGS = 15
CONVENTION_SHARE = 0.5
MAX_VIOLATIONS_LISTED = 60
LAYER_RULES = (
    ("java", "web", ("repository",), "web-to-repository", "use repositories directly, bypassing services"),
    ("java", "service", ("web",), "service-to-web", "depend on the web layer"),
    ("java", "repository", ("service", "api", "web"), "repository-upward", "depend on services or the web layer"),
    ("java", "domain", ("service", "api", "repository", "web"), "domain-upward",
     "depend on services, repositories or the web layer"),
    ("java", "dto", ("service", "api", "repository", "web"), "dto-upward",
     "depend on services, repositories or the web layer"),
    ("ts", "model", ("component", "service", "ui"), "model-to-ui", "depend on components or services"),
)
ROLE_NAME = {"web": "web", "service": "service", "repository": "repository", "domain": "domain", "dto": "DTO",
             "model": "model"}
SEVERITY_WEIGHT = {"high": 3, "medium": 2, "low": 1}
MAX_CUTS = 5
MAX_LOCATIONS = 12
GOD_MIN_LOC = 200
GOD_MIN_FAN_IN = 5
HOTSPOT_MIN_CHURN = 5


def run(out: Path) -> dict:
    meta = load_meta(out)
    graph = read_json(out / "graph.json")
    functions = read_json(out / "functions.json") if (out / "functions.json").exists() else {}
    parsed = read_json(out / "parse.json")["files"]
    cochange = read_json(out / "history.json")["cochange"]
    ctx = Context(meta["permalink_base"], graph, parsed, cochange)
    LANG_NAME.update({lang["lang"]: lang["name"] for lang in graph.get("languages", []) if lang["lang"] != "ts"})
    ctx.functions = functions

    findings = []
    findings += _module_cycles(ctx)
    class_cycles, member_of = _class_cycles(ctx)
    findings += class_cycles
    layers, crossing = _layer_violations(ctx)
    gods = _god_classes(ctx, member_of, crossing)
    findings += gods
    findings += _hotspots(ctx, member_of, crossing, skip={f["nodes"][0] for f in gods})
    findings += layers
    if (out / "duplication.json").exists():
        findings += _duplications(ctx, read_json(out / "duplication.json"))
    if (out / "endpoints.json").exists() and "security" in graph:
        findings += _endpoint_auth(ctx, read_json(out / "endpoints.json"), graph["security"])
    _rank(findings)
    write_json(out / "findings.json", findings)
    return _summary(findings)


class Context:
    def __init__(self, permalink_base: str | None, graph: dict, parsed: list[dict], cochange: list[dict]):
        self.base = permalink_base
        self.nodes = {n["id"]: n for n in graph["nodes"]}
        self.modules = {m["id"]: m for m in graph["modules"]}
        self.g = nx.DiGraph()
        self.g.add_nodes_from(self.nodes)
        self.g.add_weighted_edges_from((e["source"], e["target"], e["weight"]) for e in graph["edges"])
        self.kinds = {(e["source"], e["target"]): e.get("kinds", ["uses"]) for e in graph["edges"]}
        self.template_refs = {(e["source"], e["target"]): (e["file"], e["line"]) for e in graph["edges"] if "file" in e}
        self.mg = nx.DiGraph()
        self.mg.add_weighted_edges_from((e["source"], e["target"], e["weight"]) for e in graph["module_edges"])
        self.import_lines: dict[tuple[str, str], list[int]] = defaultdict(list)
        for f in parsed:
            for imp in f["imports"]:
                if (imp["status"] == "internal" and imp["kind"] != "template" and imp.get("target") in self.nodes
                        and imp["target"] != f["file"]):
                    self.import_lines[(f["file"], imp["target"])].append(imp["line"])
        ranked = sorted(self.nodes.values(), key=lambda n: (-n["hotspot_raw"], n["id"]))
        self.hotspot_rank = {n["id"]: i for i, n in enumerate(ranked, start=1)}
        self.partners: dict[str, list[dict]] = defaultdict(list)
        for pair in cochange:
            self.partners[pair["a"]].append({"file": pair["b"], "count": pair["count"]})
            self.partners[pair["b"]].append({"file": pair["a"], "count": pair["count"]})

    def link(self, file: str, start: int, end: int) -> dict:
        anchor = f"#L{start}" if start == end else f"#L{start}-L{end}"
        return {
            "file": file,
            "start_line": start,
            "end_line": end,
            "permalink": f"{self.base}{file}{anchor}" if self.base else None,
        }

    def import_location(self, src: str, dst: str) -> dict:
        if (src, dst) in self.template_refs:
            file, line = self.template_refs[(src, dst)]
            return self.link(file, line, line)
        line = min(self.import_lines[(src, dst)])
        return self.link(src, line, line)

    def class_location(self, file: str) -> dict:
        n = self.nodes[file]
        return self.link(file, n["start_line"], n["end_line"])

    def module_examples(self, a: str, b: str, limit: int = 3) -> list[tuple[str, str]]:
        pairs = [
            (s, t) for s, t in self.g.edges
            if self.nodes[s]["module"] == a and self.nodes[t]["module"] == b
        ]
        return sorted(pairs)[:limit]


def _finding(type_: str, key: str, severity: str, title: str, nodes: list[str], facts: list[str],
             metrics: dict, locations: list[dict], level: str) -> dict:
    return {
        "id": f"{type_}:{key}",
        "type": type_,
        "level": level,
        "severity": severity,
        "title": title,
        "nodes": nodes,
        "evidence": {"facts": facts, "metrics": metrics},
        "locations": locations[:MAX_LOCATIONS],
        "llm_assessment": None,
    }


def _module_cycles(ctx: Context) -> list[dict]:
    findings = []
    for comp in nx.strongly_connected_components(ctx.mg):
        if len(comp) < 2:
            continue
        members = sorted(comp)
        lang = ctx.modules[members[0]]["lang"]
        total_modules = sum(1 for m in ctx.modules.values() if m["lang"] == lang)
        loc = sum(ctx.modules[m]["loc"] for m in members)
        lang_loc = sum(m["loc"] for m in ctx.modules.values() if m["lang"] == lang)
        churn = sum(ctx.modules[m]["churn"] for m in members)
        sub = ctx.mg.subgraph(comp)

        two_way = []
        for a, b in sub.edges:
            if a < b and sub.has_edge(b, a):
                wa, wb = sub[a][b]["weight"], sub[b][a]["weight"]
                minor, major = ((a, b), (b, a)) if (wa, a) <= (wb, b) else ((b, a), (a, b))
                two_way.append((sub[minor[0]][minor[1]]["weight"], -sub[major[0]][major[1]]["weight"], minor, major))
        two_way.sort()

        cuts, locations = [], []
        for minor_w, neg_major_w, (src, dst), _ in two_way[:MAX_CUTS]:
            examples = ctx.module_examples(src, dst, limit=2)
            kinds = sorted({k for pair in examples for k in ctx.kinds.get(pair, ["uses"])})
            cuts.append({"from": src, "to": dst, "imports": minor_w, "reverse_imports": -neg_major_w, "kinds": kinds})
            for s, t in examples:
                locations.append(ctx.import_location(s, t))

        facts = [
            f"{len(members)} of {total_modules} {lang} modules form one dependency cycle "
            f"({loc:,} LOC, {loc / lang_loc:.1%} of {lang} code)",
            f"{len(two_way)} module pairs import each other in both directions",
        ]
        facts += [
            f"cheapest cut: {c['from']} → {c['to']} has only {_count(c['imports'], 'import', 'imports')}, "
            f"while {c['to']} → {c['from']} has {c['reverse_imports']} ({_kind_text(c['kinds'])} dependency)"
            for c in cuts[:3]
        ]
        severity = "high" if len(members) >= 3 else "medium"
        findings.append(_finding(
            "module-cycle", members[0], severity,
            _module_cycle_title(len(members), lang, cuts),
            members, facts,
            {"modules": len(members), "loc": loc, "churn": churn, "bidirectional_pairs": len(two_way),
             "module_edges": sub.number_of_edges(), "cuts": cuts},
            locations, "module",
        ))
    return findings


def _class_cycles(ctx: Context) -> tuple[list[dict], dict[str, str]]:
    findings, member_of = [], {}
    for comp in nx.strongly_connected_components(ctx.g):
        if len(comp) < 2:
            continue
        members = sorted(comp)
        modules = Counter(ctx.nodes[m]["module"] for m in members)
        if len(members) < 3 and len(modules) < 2:
            continue
        hub = min(members, key=lambda m: (-ctx.nodes[m]["fan_in"], m))
        cycle = _shortest_cycle(ctx.g.subgraph(comp), hub)
        cycle_name = f"the {len(members):,}-class dependency cycle through {ctx.nodes[hub]['label']}"
        for m in members:
            member_of[m] = cycle_name

        loc = sum(ctx.nodes[m]["loc"] for m in members)
        churn = sum(ctx.nodes[m]["churn"] for m in members)
        labels = [ctx.nodes[c]["label"] for c in cycle]
        top = sorted(members, key=lambda m: (-ctx.nodes[m]["fan_in"], m))[:5]
        facts = [
            f"{len(members):,} classes depend on each other in a cycle across {_count(len(modules), 'module', 'modules')} ({loc:,} LOC)",
            "shortest cycle through the most used class: " + " → ".join(labels + [labels[0]]),
            "most used classes in the cycle: " + ", ".join(
                f"{ctx.nodes[m]['label']} ({ctx.nodes[m]['fan_in']} dependents)" for m in top),
        ]
        if len(modules) > 1:
            facts.append("modules involved: " + ", ".join(f"{m} ({n})" for m, n in modules.most_common(6)))
        inside = Counter(_strongest(ctx.kinds.get(e, ["uses"])) for e in ctx.g.subgraph(comp).edges)
        facts.append(f"{sum(inside.values()):,} dependencies inside the cycle: " + ", ".join(
            f"{n:,} {KIND_TEXT[k]}" for k, n in sorted(inside.items(), key=lambda kv: KIND_ORDER.index(kv[0]))))
        locations = [ctx.import_location(a, b) for a, b in zip(cycle, cycle[1:] + cycle[:1])]

        if len(members) >= 20 or len(modules) >= 3:
            severity = "high"
        elif len(modules) >= 2 or len(members) >= 5:
            severity = "medium"
        else:
            severity = "low"
        if len(members) == 2:
            title = f"{labels[0]} and {labels[1]} depend on each other"
        else:
            loop = labels + [labels[0]]
            unit = "classes" if ctx.nodes[hub]["lang"] in ("java", "ts") else "files"
            if len(cycle) <= 3:
                title = f"{len(members):,} {unit} in one dependency cycle; shortest loop {' → '.join(loop)}"
            else:
                title = f"{len(members):,} {unit} in one dependency cycle through {ctx.nodes[hub]['label']}"
        findings.append(_finding(
            "class-cycle", hub, severity, title, members, facts,
            {"classes": len(members), "modules": len(modules), "loc": loc, "churn": churn,
             "cycle": cycle, "edges": ctx.g.subgraph(comp).number_of_edges()},
            locations, "class",
        ))
    return findings, member_of


def _shortest_cycle(sub: nx.DiGraph, hub: str) -> list[str]:
    best = None
    for pred in sorted(sub.predecessors(hub)):
        path = nx.shortest_path(sub, hub, pred)
        if best is None or (len(path), path) < (len(best), best):
            best = path
    return best


def _percentile(values: list[int], q: float) -> int:
    values = sorted(values)
    return values[int(q * (len(values) - 1))] if values else 0


def _thresholds(ctx: Context) -> dict[str, dict]:
    out = {}
    for lang in sorted({n["lang"] for n in ctx.nodes.values()}):
        ns = [n for n in ctx.nodes.values() if n["lang"] == lang and n["loc"] > 0]
        out[lang] = {
            "loc": max(GOD_MIN_LOC, _percentile([n["loc"] for n in ns], 0.95)),
            "loc_high": max(GOD_MIN_LOC, _percentile([n["loc"] for n in ns], 0.99)),
            "fan_in": max(GOD_MIN_FAN_IN, _percentile([n["fan_in"] for n in ns], 0.97)),
            "fan_in_high": max(GOD_MIN_FAN_IN, _percentile([n["fan_in"] for n in ns], 0.99)),
            "hotspot": 0.99,
            "hotspot_high": 0.997,
        }
    return out


def _god_classes(ctx: Context, member_of: dict[str, str], crossing: dict[str, list[str]]) -> list[dict]:
    limits = _thresholds(ctx)
    findings = []
    for node in sorted(ctx.nodes.values(), key=lambda n: n["id"]):
        t = limits[node["lang"]]
        if node["loc"] < t["loc"] or node["fan_in"] < t["fan_in"]:
            continue
        dependent_modules = {ctx.nodes[p]["module"] for p in ctx.g.predecessors(node["id"])}
        facts = [
            f"{_count(node['fan_in'], 'class', 'classes')} depend on it, from {_count(len(dependent_modules), 'module', 'modules')}",
            f"{node['loc']:,} lines of code, cyclomatic complexity {node['complexity']}",
            f"depends on {node['fan_out']} classes itself (instability {node['instability']})",
            f"changed in {node['churn']} commits in the last 12 months by {node['authors']} authors overall",
        ]
        if node["id"] in member_of:
            facts.append(f"part of {member_of[node['id']]}")
        if node["hotspot"] >= t["hotspot"]:
            facts.append(f"also hotspot #{ctx.hotspot_rank[node['id']]} of {len(ctx.nodes):,} files (changes × size)")
        facts += crossing.get(node["id"], [])
        locations = [ctx.class_location(node["id"])]
        _add_functions(ctx, node, facts, locations)
        _add_fixes(node, facts)
        _add_docs(node, facts)
        _add_cohesion(node, facts)
        _add_cochange(ctx, node["id"], facts)
        high = node["loc"] >= t["loc_high"] and node["fan_in"] >= t["fan_in_high"]
        findings.append(_finding(
            "god-class", node["id"], "high" if high else "medium",
            f"{node['label']}: {node['fan_in']} dependents, {node['loc']:,} LOC, "
            f"changed {node['churn']}× in the last year",
            [node["id"]], facts, _node_metrics(node, len(dependent_modules)),
            locations, "class",
        ))
    return findings


def _layer_violations(ctx: Context) -> tuple[list[dict], dict[str, list[str]]]:
    findings = []
    crossing: dict[str, list[str]] = defaultdict(list)
    present = sorted({n["lang"] for n in ctx.nodes.values()})
    rules = [(lang, *rule[1:]) for rule in LAYER_RULES for lang in present
             if lang == rule[0] or (rule[0] == "java" and lang not in ("java", "ts"))]
    for lang, role, targets, rule, verb in rules:
        layer = [n for n in ctx.nodes.values() if n["lang"] == lang and n["role"] == role]
        edges = sorted(
            (a, b) for a, b in ctx.g.edges
            if ctx.nodes[a]["lang"] == lang and ctx.nodes[a]["role"] == role
            and ctx.nodes[b]["role"] in targets and ctx.kinds.get((a, b)) != ["type"]
        )
        if not edges or not layer:
            continue
        sources = sorted({a for a, _ in edges})
        share = len(sources) / len(layer)
        per_source = Counter(a for a, _ in edges)
        for a, n in per_source.items():
            crossing[a].append(f"crosses the layering ({_count(n, 'dependency', 'dependencies')}): "
                               f"{verb_singular(verb)}")
        per_target = Counter(b for _, b in edges)
        kinds = Counter(_strongest(ctx.kinds.get(e, ["uses"])) for e in edges)
        modules = Counter(ctx.nodes[a]["module"] for a in sources)
        convention = share >= CONVENTION_SHARE
        role_name = ROLE_NAME.get(role, role)

        facts = [
            f"{len(sources)} of {len(layer)} {role_name} classes ({share:.0%}) {verb}, "
            f"through {_count(len(edges), 'dependency', 'dependencies')}",
            "kind of dependency: " + ", ".join(
                f"{n:,} {KIND_TEXT[k]}" for k, n in sorted(kinds.items(), key=lambda kv: KIND_ORDER.index(kv[0]))),
            "most affected: " + ", ".join(
                f"{ctx.nodes[a]['label']} ({n})" for a, n in sorted(per_source.items(), key=lambda kv: (-kv[1], kv[0]))[:5]),
            "most used across the boundary: " + ", ".join(
                f"{ctx.nodes[b]['label']} ({n})" for b, n in sorted(per_target.items(), key=lambda kv: (-kv[1], kv[0]))[:5]),
            "modules: " + ", ".join(f"{m} ({n})" for m, n in modules.most_common(5)),
        ]
        if convention:
            facts.append("this is what most classes of the layer do, so it reads as a team convention to confirm, "
                         "not an isolated slip")
            severity = "low"
            title = f"Most {role_name} classes ({share:.0%}) {verb}"
        else:
            severity = "high" if len(sources) >= 10 else "medium"
            title = f"{len(sources)} {role_name} classes {verb}"

        top_sources = sorted(per_source, key=lambda a: (-per_source[a], a))
        first_edge = {}
        for a, b in edges:
            first_edge.setdefault(a, (a, b))
        locations = [ctx.import_location(*first_edge[a]) for a in top_sources[:MAX_LOCATIONS]]
        listed = set(top_sources[:MAX_VIOLATIONS_LISTED])
        violations = []
        for a, b in edges:
            if a in listed:
                loc = ctx.import_location(a, b)
                violations.append({"source": a, "target": b, "kinds": ctx.kinds.get((a, b), ["uses"]),
                                   "file": loc["file"], "line": loc["start_line"]})
        violations = violations[:MAX_VIOLATIONS_LISTED * 3]
        findings.append(_finding(
            "layer-violation", f"{lang}:{rule}", severity, title,
            sorted(set(sources) | {b for _, b in edges}), facts,
            {"rule": rule, "classes": len(sources), "layer_size": len(layer), "share": round(share, 3),
             "violations_total": len(edges), "loc": sum(ctx.nodes[a]["loc"] for a in sources),
             "churn": sum(ctx.nodes[a]["churn"] for a in sources), "violations": violations,
             "sources": sources},
            locations, "class",
        ))
    return findings, crossing


def _duplications(ctx: Context, dup: dict) -> list[dict]:
    findings = []
    for clone in dup["clones"]:
        if len(findings) >= MAX_CLONE_FINDINGS or clone["lines"] < MIN_CLONE_LINES:
            break
        a, b = clone["a"], clone["b"]
        na, nb = ctx.nodes.get(a["file"]), ctx.nodes.get(b["file"])
        if not na or not nb:
            continue
        same_file = a["file"] == b["file"]
        where = "inside one file" if same_file else (
            f"in the same module {na['module']}" if na["module"] == nb["module"] else
            f"across modules {na['module']} and {nb['module']}")
        facts = [
            f"{clone['lines']} normalized lines are identical {where} (strings masked, blank lines, comments "
            f"and imports ignored)",
            f"{na['label']} lines {a['start_line']}–{a['end_line']} and {nb['label']} lines "
            f"{b['start_line']}–{b['end_line']}",
            f"changes in the last year: {na['label']} {na['churn']}"
            + ("" if same_file else f", {nb['label']} {nb['churn']}"),
        ]
        newer = max(na.get("first_commit", ""), nb.get("first_commit", ""))
        if newer:
            facts.append(f"the newer copy's file was first committed on {newer}")
        if clone["lines"] >= 80:
            severity = "high"
        elif clone["lines"] >= 35:
            severity = "medium"
        else:
            severity = "low"
        label = na["label"] if same_file else f"{na['label']} and {nb['label']}"
        findings.append(_finding(
            "duplication", f"{a['file']}:{a['start_line']}:{b['file']}:{b['start_line']}", severity,
            f"{clone['lines']} duplicated lines in {label}",
            sorted({a["file"], b["file"]}), facts,
            {"lines": clone["lines"], "loc": clone["lines"], "churn": na["churn"] + (0 if same_file else nb["churn"]),
             "same_file": same_file},
            [ctx.link(a["file"], a["start_line"], a["end_line"]), ctx.link(b["file"], b["start_line"], b["end_line"])],
            "class",
        ))
    return findings


def _endpoint_auth(ctx: Context, web: list[dict], security: dict) -> list[dict]:
    if security["convention"] != "annotations":
        return []
    by_file: dict[str, list[dict]] = defaultdict(list)
    for e in web:
        by_file[e["file"]].append(e)
    usual = " and ".join(f"@{a['name']}" for a in security["annotations"][:2])
    findings = []
    for file, eps in sorted(by_file.items()):
        open_eps = [e for e in eps if e["status"] == "undeclared"]
        if not open_eps or file not in ctx.nodes:
            continue
        node = ctx.nodes[file]
        mutating = [e for e in open_eps if e["verb"] in MUTATING]
        facts = [
            f"{_count(len(open_eps), 'of its endpoints has', 'of its endpoints have')} no authorization annotation "
            f"and call{'s' if len(open_eps) == 1 else ''} no recognised permission check ({len(eps)} endpoints in total)",
            f"the repo declares authorization with annotations on {security['annotated']:,} of "
            f"{security['endpoints']:,} endpoints, mostly {usual}",
        ]
        facts += [f"{e['verb']} {e['path']} → {e['name']}() at line {e['line']}" for e in open_eps[:MAX_ENDPOINTS_LISTED]]
        if len(open_eps) > MAX_ENDPOINTS_LISTED:
            facts.append(f"and {len(open_eps) - MAX_ENDPOINTS_LISTED} more")
        declared = sorted({a for e in eps for a in e["auth"]})
        if declared:
            facts.append(f"other endpoints in this class use {', '.join('@' + a for a in declared)}")
        facts.append("not proof of a hole: a token in the path, a filter or the security configuration may protect "
                     "these endpoints, so each needs a reviewer's look")
        title = (f"{node['label']}: {_count(len(open_eps), 'endpoint declares', 'endpoints declare')} no authorization"
                 + (f" ({len(mutating)} change data)" if mutating else ""))
        findings.append(_finding(
            "endpoint-auth", file, "medium" if mutating else "low", title, [file], facts,
            {"loc": node["loc"], "churn": node["churn"], "endpoints": len(eps), "undeclared": len(open_eps),
             "mutating": len(mutating), "module": node["module"]},
            [ctx.link(file, e["start_line"], e["end_line"]) for e in open_eps],
            "class",
        ))
    return findings


def verb_singular(verb: str) -> str:
    return verb.replace("use ", "uses ", 1).replace("depend on ", "depends on ", 1)


def _hotspots(ctx: Context, member_of: dict[str, str], crossing: dict[str, list[str]], skip: set[str]) -> list[dict]:
    limits = _thresholds(ctx)
    findings = []
    for node in sorted(ctx.nodes.values(), key=lambda n: n["id"]):
        t = limits[node["lang"]]
        if node["id"] in skip or node["hotspot"] < t["hotspot"] or node["churn"] < HOTSPOT_MIN_CHURN:
            continue
        facts = [
            f"changed in {node['churn']} commits in the last 12 months ({node['churn_lines']:,} lines touched)",
            f"{node['loc']:,} lines of code, cyclomatic complexity {node['complexity']}",
            f"{node['authors']} authors over its lifetime, used by {_count(node['fan_in'], 'class', 'classes')}",
        ]
        if node["id"] in member_of:
            facts.append(f"part of {member_of[node['id']]}")
        facts.append(f"hotspot #{ctx.hotspot_rank[node['id']]} of {len(ctx.nodes):,} files (changes × size)")
        facts += crossing.get(node["id"], [])
        locations = [ctx.class_location(node["id"])]
        _add_functions(ctx, node, facts, locations)
        _add_fixes(node, facts)
        _add_docs(node, facts)
        _add_cohesion(node, facts)
        _add_cochange(ctx, node["id"], facts)
        dependent_modules = {ctx.nodes[p]["module"] for p in ctx.g.predecessors(node["id"])}
        findings.append(_finding(
            "hotspot", node["id"], "high" if node["hotspot"] >= t["hotspot_high"] else "medium",
            f"{node['label']}: {node['loc']:,} LOC changed {node['churn']}× in the last year",
            [node["id"]], facts, _node_metrics(node, len(dependent_modules)),
            locations, "class",
        ))
    return findings


COMPLEX_FUNCTION = 10
LISTED_FUNCTIONS = 3


def _complex_functions(ctx: "Context", file: str) -> list[dict]:
    fns = [fn for fn in ctx.functions.get(file, []) if fn["complexity"] >= COMPLEX_FUNCTION]
    return sorted(fns, key=lambda fn: (-fn["complexity"], fn["start_line"]))[:LISTED_FUNCTIONS]


def _add_functions(ctx: "Context", node: dict, facts: list[str], locations: list[dict]) -> None:
    complex_ones = _complex_functions(ctx, node["id"])
    if not complex_ones:
        return
    total = len(ctx.functions.get(node["id"], []))
    facts.append(f"most complex of its {total} functions: " + "; ".join(
        f"{fn['name']} (complexity {fn['complexity']}, lines {fn['start_line']}–{fn['end_line']})" for fn in complex_ones))
    locations += [ctx.link(node["id"], fn["start_line"], fn["end_line"]) for fn in complex_ones]


def _add_docs(node: dict, facts: list[str]) -> None:
    total = node.get("documentable_methods", 0)
    if not total:
        return
    head = "has a class doc comment" if node.get("doc") else "has no class doc comment"
    facts.append(f"{head}; {node['documented_methods']} of its {total} public methods are documented "
                 f"({node['documented_methods'] / total:.0%}, overrides and lifecycle hooks not counted)")


def _add_fixes(node: dict, facts: list[str]) -> None:
    if node.get("fixes") and node["churn"]:
        facts.append(f"{node['fixes']} of its {node['churn']} changes in the last year were bug fixes "
                     f"({node['fixes'] / node['churn']:.0%}, by commit message)")


def _add_cohesion(node: dict, facts: list[str]) -> None:
    c = node.get("cohesion")
    if not c or c["methods"] < 5:
        return
    facts.append(
        f"methods share little state: {c['tcc']:.0%} of method pairs use a common field (TCC); "
        f"{c['narrow_fields']} of {c['fields']} fields are used by at most 2 of {c['methods']} methods"
    )
    if c.get("dependencies"):
        facts.append(
            f"{c['narrow_dependencies']} of its {c['dependencies']} injected dependencies serve at most 2 methods"
            + (": " + "; ".join(f"{e['field']} only in {', '.join(e['methods'])}" for e in c["narrow_examples"][:3])
               if c["narrow_examples"] else "")
        )
    real_groups = [g for g in c["groups"] if g["size"] >= 2]
    if len(real_groups) >= 2:
        facts.append(f"methods fall into {len(real_groups)} groups that share no fields (LCOM4 {c['lcom4']}): " + "; ".join(
            f"{g['size']} methods using {', '.join(g['fields'][:3])}" for g in real_groups[:3]))


def _add_cochange(ctx: Context, file: str, facts: list[str]) -> None:
    partners = sorted(ctx.partners.get(file, []), key=lambda p: (-p["count"], p["file"]))
    partners = [p for p in partners if p["file"] in ctx.nodes][:3]
    if partners:
        facts.append("usually changes together with " + ", ".join(
            f"{ctx.nodes[p['file']]['label']} ({p['count']}×)" for p in partners))


KIND_ORDER = ("extends", "implements", "injects", "field", "template", "uses", "type")
KIND_TEXT = {
    "extends": "inheritance",
    "implements": "interface implementation",
    "injects": "injection",
    "field": "field",
    "template": "template use",
    "uses": "other use",
    "type": "type-only",
}


LANG_NAME = {"java": "Java", "ts": "TypeScript"}


def _short(module: str) -> str:
    return module.split("/", 1)[-1]


def _module_cycle_title(count: int, lang: str, cuts: list[dict]) -> str:
    title = f"{count} {LANG_NAME.get(lang, lang)} modules in one dependency cycle"
    if cuts:
        c = cuts[0]
        title += f"; cheapest cut: {_short(c['from'])} → {_short(c['to'])} ({_count(c['imports'], 'import', 'imports')})"
    return title


def _strongest(kinds: list[str]) -> str:
    return min(kinds, key=KIND_ORDER.index)


def _kind_text(kinds: list[str]) -> str:
    return " and ".join(KIND_TEXT[k] for k in sorted(kinds, key=KIND_ORDER.index)) or "other use"


def _count(n: int, one: str, many: str) -> str:
    return f"{n:,} {one if n == 1 else many}"


def _node_metrics(node: dict, dependent_modules: int) -> dict:
    keys = ("loc", "complexity", "fan_in", "fan_out", "instability", "churn", "churn_lines", "commits",
            "authors", "hotspot", "fixes")
    return {**{k: node[k] for k in keys}, "dependent_modules": dependent_modules, "module": node["module"]}


def _score(f: dict) -> float:
    m = f["evidence"]["metrics"]
    size = 1 + math.log1p(m["loc"] / 1000)
    churn = 1 + math.log1p(m["churn"] / 10)
    return round(SEVERITY_WEIGHT[f["severity"]] * size * churn, 4)


def _rank(findings: list[dict]) -> None:
    for f in findings:
        f["score"] = _score(f)
    findings.sort(key=lambda f: (-f["score"], f["id"]))
    taken: Counter = Counter()
    headline = []
    for f in findings:
        if f["severity"] != "low" and len(headline) < HEADLINE and taken[f["type"]] < HEADLINE_QUOTA.get(f["type"], 3):
            taken[f["type"]] += 1
            headline.append(f)
    chosen = {f["id"] for f in headline}
    findings[:] = headline + [f for f in findings if f["id"] not in chosen]
    for i, f in enumerate(findings, start=1):
        f["rank"] = i
        f["headline"] = f["id"] in chosen


def _summary(findings: list[dict]) -> dict:
    return {
        "findings": f"{len(findings)} " + str(dict(sorted(Counter(f["type"] for f in findings).items()))),
        "severity": dict(sorted(Counter(f["severity"] for f in findings).items())),
        "headline": [f"#{f['rank']:<2} {f['score']:>6.2f} {f['severity']:<6} {f['type']:<12} {f['title']}"
                     for f in findings[:HEADLINE]],
    }
