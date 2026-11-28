from collections import Counter, defaultdict
from pathlib import Path

import networkx as nx

from analyzer import generic
from analyzer.common import common_root, read_json, update_stats, write_json
from analyzer.roles import role_of
from analyzer.security import endpoints

SCHEMA_VERSION = 2
SPLIT_SHARE = 0.2
MAX_CHILDREN = 20
CORE_FAN_IN = 0.9

def run(out: Path) -> dict:
    parsed = read_json(out / "parse.json")["files"]
    inventory = {f["file"]: f for f in read_json(out / "inventory.json")["files"]}
    history = read_json(out / "history.json")["files"]

    module_of, roots = {}, {}
    for lang in sorted({f["lang"] for f in parsed}):
        sep, outside_depth = (".", 3) if lang == "java" else ("/", 2)
        files = {
            f["file"]: [s for s in (_package(f).split(".") if lang == "java" else f["file"].split("/")[:-1]) if s]
            for f in parsed if f["lang"] == lang
        }
        root = common_root(list(files.values()))
        roots[lang] = sep.join(root)
        module_of.update(_assign_modules(files, root, lang, sep, outside_depth))

    nodes = {}
    all_functions: dict[str, list[dict]] = {}
    for f in parsed:
        path = f["file"]
        inv = inventory.get(path, {})
        hist = history.get(path, {})
        primary = _primary_type(path, f["types"], exact=f["lang"] not in ("java", "ts"))
        parts = f.get("companions", [])
        unit = hist.get("component")
        nodes[path] = {
            "id": path,
            "label": primary["name"] if primary else "/".join(path.split("/")[-2:]),
            "lang": f["lang"],
            "module": module_of[path],
            "loc": inv.get("code", 0) + sum(inventory.get(p, {}).get("code", 0) for p in parts),
            "complexity": inv.get("complexity", 0),
            "commits": unit["commits"] if unit else hist.get("commits", 0),
            "churn": unit["recent_commits"] if unit else hist.get("recent_commits", 0),
            "churn_lines": unit["recent_lines"] if unit else hist.get("recent_lines", 0),
            "fixes": unit.get("recent_fix_commits", 0) if unit else hist.get("recent_fix_commits", 0),
            "authors": hist.get("authors", 0),
            "first_commit": hist.get("first", ""),
            "start_line": primary["start_line"] if primary else 1,
            "end_line": primary["end_line"] if primary else inv.get("lines", 1),
            "kind": primary["kind"] if primary else "file",
            "role": role_of(f["lang"], path, primary, f.get("package", ""), f.get("markers", []), f["types"]),
            "methods": sum(t.get("methods", 0) for t in f["types"]),
            "public_methods": sum(t.get("public_methods", 0) for t in f["types"]),
            "fields": sum(t.get("field_count", 0) for t in f["types"]),
            "doc": bool(primary and primary.get("doc")),
            "documentable_methods": sum(t.get("documentable_methods", 0) for t in f["types"]),
            "documented_methods": sum(t.get("documented_methods", 0) for t in f["types"]),
        }
        if parts:
            nodes[path]["companions"] = parts
            nodes[path]["own_loc"] = inv.get("code", 0)
        functions = _functions(f)
        all_functions[path] = functions
        nodes[path]["functions"] = len(functions)
        nodes[path]["max_complexity"] = max((fn["complexity"] for fn in functions), default=0)
        cohesion = (primary or {}).get("cohesion")
        if cohesion:
            nodes[path]["cohesion"] = cohesion

    weights: Counter = Counter()
    first_line: dict[tuple[str, str], int] = {}
    template_ref: dict[tuple[str, str], tuple[str, int]] = {}
    for f in parsed:
        for imp in f["imports"]:
            target = imp.get("target")
            if imp["status"] == "internal" and target in nodes and target != f["file"]:
                key = (f["file"], target)
                weights[key] += 1
                if imp["kind"] == "template":
                    template_ref[key] = min(template_ref.get(key, (imp["file"], imp["line"])), (imp["file"], imp["line"]))
                else:
                    first_line[key] = min(first_line.get(key, imp["line"]), imp["line"])

    g = nx.DiGraph()
    g.add_nodes_from(nodes)
    g.add_weighted_edges_from((a, b, w) for (a, b), w in weights.items())
    for path, node in nodes.items():
        node["fan_in"] = g.in_degree(path)
        node["fan_out"] = g.out_degree(path)
        node["instability"] = _instability(node["fan_in"], node["fan_out"])
        node["hotspot_raw"] = node["churn"] * node["loc"]
    _percentile(nodes.values(), "hotspot_raw", "hotspot")

    documentation = _documentation(nodes)
    languages = _languages(parsed, inventory, nodes)
    web, security = endpoints(parsed)
    for e in web:
        node = nodes[e["file"]]
        node["endpoints"] = node.get("endpoints", 0) + 1
        node["undeclared_endpoints"] = node.get("undeclared_endpoints", 0) + (e["status"] == "undeclared")
    modules, module_edges = _module_graph(nodes, weights)
    node_list = sorted(nodes.values(), key=lambda n: n["id"])
    relations = {f["file"]: f.get("relations", {}) for f in parsed}
    edge_list = [_edge(a, b, w, first_line, template_ref, relations) for (a, b), w in sorted(weights.items())]
    write_json(out / "graph.json", {
        "nodes": node_list,
        "edges": edge_list,
        "modules": modules,
        "module_edges": module_edges,
        "roots": roots,
        "documentation": documentation,
        "languages": languages,
        "security": security,
        "schema_version": SCHEMA_VERSION,
    }, compact=True)
    write_json(out / "functions.json", {k: v for k, v in sorted(all_functions.items()) if v}, compact=True)
    write_json(out / "endpoints.json", web, compact=True)
    update_stats(out, modules=len(modules), edges=len(edge_list),
                 functions=sum(len(v) for v in all_functions.values()),
                 core_doc_coverage=documentation["core"]["method_share"],
                 endpoints=security["endpoints"], endpoint_auth_share=security["annotated_share"])
    return _summary(node_list, edge_list, modules, module_edges)


def _package(f: dict) -> str:
    if f["package"]:
        return f["package"]
    head, marker, rest = f["file"].rpartition("/java/")
    return rest.rsplit("/", 1)[0].replace("/", ".") if marker else ""


def _assign_modules(files: dict[str, list[str]], root: list[str], lang: str, sep: str, outside_depth: int) -> dict[str, str]:
    result, inside = {}, {}
    for f, segs in files.items():
        if segs[:len(root)] == root:
            inside[f] = tuple(segs[len(root):])
        else:
            result[f] = f"{lang}/" + sep.join(segs[:outside_depth] or ["(root)"])

    modules = {(): (root[-1] if root else "(root)",)}
    for rest in inside.values():
        if rest:
            modules[rest[:1]] = rest[:1]
    blocked = set()
    while inside:
        owner = {f: _owner(rest, modules) for f, rest in inside.items()}
        counts = Counter(owner.values())
        candidates = [m for m, n in counts.items() if n / len(inside) > SPLIT_SHARE and m not in blocked]
        if not candidates:
            break
        prefix = min(candidates, key=lambda m: (-counts[m], m))
        members = [inside[f] for f, m in owner.items() if m == prefix]
        deeper = prefix
        while True:
            children = {r[len(deeper)] for r in members if len(r) > len(deeper)}
            if len(children) != 1:
                break
            deeper = deeper + (children.pop(),)
        children = sorted({r[len(deeper)] for r in members if len(r) > len(deeper)})
        if len(children) < 2:
            blocked.add(prefix)
            continue
        size = Counter(r[len(deeper)] for r in members if len(r) > len(deeper))
        kept = set(sorted(children, key=lambda c: (-size[c], c))[:MAX_CHILDREN - 1])
        name = modules.pop(prefix)
        for child in children:
            modules[deeper + (child,)] = name + ((child,) if child in kept else ("(other)",))
            if child not in kept:
                blocked.add(deeper + (child,))
        if any(len(r) <= len(deeper) for r in members):
            modules[prefix] = name
            blocked.add(prefix)

    for f, rest in inside.items():
        result[f] = f"{lang}/" + sep.join(modules[_owner(rest, modules)])
    return result


def _owner(rest: tuple, modules: dict) -> tuple:
    for k in range(len(rest), -1, -1):
        if rest[:k] in modules:
            return rest[:k]
    return ()


def _primary_type(path: str, types: list[dict], exact: bool = False) -> dict | None:
    filename = path.rsplit("/", 1)[-1]
    stem = filename.rsplit(".", 1)[0].replace("-", "").replace(".", "").replace("_", "").lower()
    top = [t for t in types if "." not in t["name"]]
    for t in top:
        if t["name"].lower() == stem:
            return t
    classes = [t for t in top if t["kind"] == "class"]
    if exact or not classes:
        return None
    return min(classes, key=lambda t: (t["start_line"] - t["end_line"], t["start_line"]))


def _edge(a: str, b: str, weight: int, first_line: dict, template_ref: dict, relations: dict) -> dict:
    edge = {"source": a, "target": b, "weight": weight, "kinds": relations[a].get(b, ["uses"])}
    if (a, b) in first_line:
        edge["line"] = first_line[(a, b)]
    else:
        edge["file"], edge["line"] = template_ref[(a, b)]
    return edge


def _functions(f: dict) -> list[dict]:
    found = [{**fn, "type": t["name"]} for t in f["types"] for fn in t.get("functions", [])]
    found += [{**fn, "type": None} for fn in f.get("functions", [])]
    return sorted(found, key=lambda fn: (fn["start_line"], fn["name"]))


def _instability(fan_in: int, fan_out: int) -> float:
    total = fan_in + fan_out
    return round(fan_out / total, 3) if total else 0.0


def _percentile(items, key: str, target: str) -> None:
    items = list(items)
    ordered = sorted(items, key=lambda n: (n[key], n["id"]))
    positive = [n for n in ordered if n[key] > 0]
    for n in ordered:
        n[target] = 0.0
    for i, n in enumerate(positive):
        n[target] = round((i + 1) / len(positive), 4)


def _languages(parsed: list[dict], inventory: dict, nodes: dict) -> list[dict]:
    names: dict[str, Counter] = defaultdict(Counter)
    for f in parsed:
        names[f["lang"]][inventory.get(f["file"], {}).get("language", f["lang"])] += 1
    out = []
    for lang, counts in names.items():
        members = [n for n in nodes.values() if n["lang"] == lang]
        out.append({
            "lang": lang,
            "name": "TypeScript" if lang == "ts" else counts.most_common(1)[0][0],
            "precision": generic.precision(lang),
            "files": len(members),
            "loc": sum(n["loc"] for n in members),
        })
    return sorted(out, key=lambda l: (-l["loc"], l["lang"]))


def _documentation(nodes: dict) -> dict:
    core = set()
    for lang in sorted({n["lang"] for n in nodes.values()}):
        used = sorted(n["fan_in"] for n in nodes.values() if n["lang"] == lang and n["fan_in"] > 0)
        if used:
            limit = used[int(CORE_FAN_IN * (len(used) - 1))]
            core |= {n["id"] for n in nodes.values() if n["lang"] == lang and n["fan_in"] >= limit}
    return {
        "core_rule": f"fan-in at or above the {CORE_FAN_IN:.0%} percentile of its language",
        "core": _doc_share([nodes[i] for i in sorted(core)]),
        "all": _doc_share(list(nodes.values())),
    }


def _doc_share(nodes: list[dict]) -> dict:
    typed = [n for n in nodes if n["kind"] != "file"]
    methods = sum(n["documentable_methods"] for n in nodes)
    documented = sum(n["documented_methods"] for n in nodes)
    return {
        "classes": len(typed),
        "documented_classes": sum(n["doc"] for n in typed),
        "class_share": round(sum(n["doc"] for n in typed) / len(typed), 4) if typed else 0.0,
        "methods": methods,
        "documented_methods": documented,
        "method_share": round(documented / methods, 4) if methods else 0.0,
    }


def _module_graph(nodes: dict, weights: Counter) -> tuple[list[dict], list[dict]]:
    agg: dict[str, dict] = defaultdict(lambda: {"files": 0, "loc": 0, "churn": 0, "hotspot_raw": 0, "lang": None,
                                                "methods": 0, "documented": 0})
    for n in nodes.values():
        m = agg[n["module"]]
        m["files"] += 1
        m["methods"] += n["documentable_methods"]
        m["documented"] += n["documented_methods"]
        m["loc"] += n["loc"]
        m["churn"] += n["churn"]
        m["hotspot_raw"] += n["hotspot_raw"]
        m["lang"] = n["lang"]

    edges: Counter = Counter()
    file_pairs: Counter = Counter()
    for (a, b), w in weights.items():
        ma, mb = nodes[a]["module"], nodes[b]["module"]
        if ma != mb:
            edges[(ma, mb)] += w
            file_pairs[(ma, mb)] += 1

    fan_in, fan_out = Counter(), Counter()
    for ma, mb in edges:
        fan_out[ma] += 1
        fan_in[mb] += 1

    modules = []
    for name, m in agg.items():
        modules.append({
            "id": name,
            "lang": m["lang"],
            "files": m["files"],
            "loc": m["loc"],
            "churn": m["churn"],
            "hotspot_raw": m["hotspot_raw"],
            "fan_in": fan_in[name],
            "fan_out": fan_out[name],
            "instability": _instability(fan_in[name], fan_out[name]),
            "doc_coverage": round(m["documented"] / m["methods"], 4) if m["methods"] else None,
        })
    _percentile(modules, "hotspot_raw", "hotspot")
    modules.sort(key=lambda m: m["id"])
    module_edges = [
        {"source": a, "target": b, "weight": w, "file_edges": file_pairs[(a, b)]} for (a, b), w in sorted(edges.items())
    ]
    return modules, module_edges


def _summary(nodes, edges, modules, module_edges) -> dict:
    mg = nx.DiGraph()
    mg.add_edges_from((e["source"], e["target"]) for e in module_edges)
    cg = nx.DiGraph()
    cg.add_edges_from((e["source"], e["target"]) for e in edges)
    module_sccs = sorted((len(c) for c in nx.strongly_connected_components(mg) if len(c) > 1), reverse=True)
    class_sccs = sorted((len(c) for c in nx.strongly_connected_components(cg) if len(c) > 1), reverse=True)
    biggest = sorted(modules, key=lambda m: (-m["loc"], m["id"]))[:10]
    hot = sorted(nodes, key=lambda n: (-n["hotspot_raw"], n["id"]))[:10]
    fan = sorted(nodes, key=lambda n: (-n["fan_in"], n["id"]))[:5]
    return {
        "nodes": len(nodes),
        "edges": len(edges),
        "modules": f"{len(modules)} ({sum(m['lang'] == 'java' for m in modules)} java, {sum(m['lang'] == 'ts' for m in modules)} ts)",
        "module_edges": len(module_edges),
        "module_cycles (scc sizes)": module_sccs[:8],
        "class_cycles (scc sizes)": f"{len(class_sccs)} sccs, largest {class_sccs[:5]}",
        "largest_modules": [f"{m['loc']:>7} loc  in {m['fan_in']:>2} out {m['fan_out']:>2}  {m['id']}" for m in biggest],
        "top_fan_in": [f"{n['fan_in']:>5}  {n['label']}  ({n['module']})" for n in fan],
        "top_hotspots": [f"{n['churn']:>4}c x {n['loc']:>5} loc  {n['label']}  ({n['module']})" for n in hot],
    }
