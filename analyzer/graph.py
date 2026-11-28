from collections import Counter, defaultdict
from pathlib import Path

import networkx as nx

from analyzer.common import read_json, update_stats, write_json

ROOT_SHARE = 0.8


def run(out: Path) -> dict:
    parsed = read_json(out / "parse.json")["files"]
    inventory = {f["file"]: f for f in read_json(out / "inventory.json")["files"]}
    history = read_json(out / "history.json")["files"]

    java_root = _common_root([f["package"].split(".") for f in parsed if f["lang"] == "java" and f["package"]])
    ts_root = _common_root([f["file"].split("/")[:-1] for f in parsed if f["lang"] == "ts"])

    nodes = {}
    for f in parsed:
        path = f["file"]
        inv = inventory.get(path, {})
        hist = history.get(path, {})
        primary = _primary_type(path, f["types"])
        nodes[path] = {
            "id": path,
            "label": primary["name"] if primary else path.rsplit("/", 1)[-1],
            "lang": f["lang"],
            "module": _java_module(_package(f), java_root) if f["lang"] == "java" else _ts_module(path, ts_root),
            "loc": inv.get("code", 0),
            "complexity": inv.get("complexity", 0),
            "commits": hist.get("commits", 0),
            "churn": hist.get("recent_commits", 0),
            "churn_lines": hist.get("recent_lines", 0),
            "authors": hist.get("authors", 0),
            "start_line": primary["start_line"] if primary else 1,
            "end_line": primary["end_line"] if primary else inv.get("lines", 1),
        }

    weights: Counter = Counter()
    for f in parsed:
        for imp in f["imports"]:
            target = imp.get("target")
            if imp["status"] == "internal" and target in nodes and target != f["file"]:
                weights[(f["file"], target)] += 1

    g = nx.DiGraph()
    g.add_nodes_from(nodes)
    g.add_weighted_edges_from((a, b, w) for (a, b), w in weights.items())
    for path, node in nodes.items():
        node["fan_in"] = g.in_degree(path)
        node["fan_out"] = g.out_degree(path)
        node["instability"] = _instability(node["fan_in"], node["fan_out"])
        node["hotspot_raw"] = node["churn"] * node["loc"]
    _percentile(nodes.values(), "hotspot_raw", "hotspot")

    modules, module_edges = _module_graph(nodes, weights)
    node_list = sorted(nodes.values(), key=lambda n: n["id"])
    edge_list = [{"source": a, "target": b, "weight": w} for (a, b), w in sorted(weights.items())]
    write_json(out / "graph.json", {
        "nodes": node_list,
        "edges": edge_list,
        "modules": modules,
        "module_edges": module_edges,
        "roots": {"java": ".".join(java_root), "ts": "/".join(ts_root)},
    }, compact=True)
    update_stats(out, modules=len(modules), edges=len(edge_list))
    return _summary(node_list, edge_list, modules, module_edges)


def _common_root(paths: list[list[str]]) -> list[str]:
    root: list[str] = []
    while True:
        counts = Counter(p[len(root)] for p in paths if len(p) > len(root) and p[:len(root)] == root)
        if not counts:
            return root
        segment, n = min(counts.items(), key=lambda kv: (-kv[1], kv[0]))
        if n / len(paths) < ROOT_SHARE:
            return root
        root = root + [segment]


def _package(f: dict) -> str:
    if f["package"]:
        return f["package"]
    head, marker, rest = f["file"].rpartition("/java/")
    return rest.rsplit("/", 1)[0].replace("/", ".") if marker else ""


def _java_module(package: str, root: list[str]) -> str:
    parts = package.split(".") if package else []
    if parts[:len(root)] == root:
        rest = parts[len(root):]
        return "java/" + (rest[0] if rest else root[-1])
    return "java/" + ".".join(parts[:3] or ["(default)"])


def _ts_module(path: str, root: list[str]) -> str:
    parts = path.split("/")[:-1]
    if root and parts[:len(root)] == root:
        rest = parts[len(root):]
        return "ts/" + (rest[0] if rest else root[-1])
    return "ts/" + "/".join(parts[:2] or ["(root)"])


def _primary_type(path: str, types: list[dict]) -> dict | None:
    filename = path.rsplit("/", 1)[-1]
    stem = filename.rsplit(".", 1)[0].replace("-", "").replace(".", "").replace("_", "").lower()
    top = [t for t in types if "." not in t["name"]]
    for t in top:
        if t["name"].lower() == stem:
            return t
    classes = [t for t in top if t["kind"] == "class"] or top
    if not classes:
        return None
    return min(classes, key=lambda t: (t["start_line"] - t["end_line"], t["start_line"]))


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


def _module_graph(nodes: dict, weights: Counter) -> tuple[list[dict], list[dict]]:
    agg: dict[str, dict] = defaultdict(lambda: {"files": 0, "loc": 0, "churn": 0, "hotspot_raw": 0, "lang": None})
    for n in nodes.values():
        m = agg[n["module"]]
        m["files"] += 1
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
