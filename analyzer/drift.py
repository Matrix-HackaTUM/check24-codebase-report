import posixpath
from collections import Counter, defaultdict
from pathlib import Path

import networkx as nx

from analyzer.common import load_meta, read_json, write_json
from analyzer.drift_context import judge, pull_request, related_prs
from analyzer.judge import repo_symbols
from analyzer.llm import Client, LLMError, save_usage

SNAPSHOT_SUFFIX = "-before"
TOP_GROWTH = 6
TOP_EDGES = 6
TOP_HOTSPOTS = 8
HOTSPOT_POOL = 50
KEY_MODULES = 5
WINDOW_MONTHS = 24
NEW_FILE_PERCENTILE = 0.95
JUDGED = {"module-cycle": 1, "class-cycle": 1, "module-growth": 2, "new-dependency": 2, "core-instability": 1,
          "emerging-hotspot": 2}


def run(out: Path, dry_run: bool = False) -> dict:
    before_dir = out.parent / f"{out.name}{SNAPSHOT_SUFFIX}"
    if not (before_dir / "graph.json").is_file():
        return {"skipped": f"no before snapshot in {before_dir}"}
    after_meta, before_meta = load_meta(out), load_meta(before_dir)
    after, before = read_json(out / "graph.json"), read_json(before_dir / "graph.json")
    history = read_json(out / "history.json")
    after_findings = read_json(out / "findings.json")
    before_findings = read_json(before_dir / "findings.json")

    renamed = history.get("renamed_from", {})
    after_module = {n["id"]: n["module"] for n in after["nodes"]}
    module_of = _module_mapper(after["nodes"])
    for n in before["nodes"]:
        current = renamed.get(n["id"], n["id"])
        n["current_path"] = current if current in after_module else None
        n["mapped_module"] = after_module.get(current) or module_of(n["id"]) or "(removed code)"
    for n in after["nodes"]:
        n["mapped_module"] = n["module"]

    a_mod, b_mod = _module_view(after), _module_view(before)
    drift = {
        "before": _snapshot(before_meta, before),
        "after": _snapshot(after_meta, after),
        "cutoff": history["window"]["ai_era_cutoff"],
        "architecture": _architecture(a_mod, b_mod, after, after_findings, before_findings),
        "hotspots": _emerging_hotspots(after, before),
        "signals": _signals(history, after, after_meta) + _duplication_signal(out, before_dir, history)
        + _doc_signal(before, after) + _auth_signal(before, after),
    }
    judged = _with_pr_context(drift, after, before, after_meta, history, out, dry_run)
    write_json(out / "drift.json", drift)
    return {
        "judged": judged,
        "before": f"{before_meta['sha'][:10]} ({before_meta['commit_date'][:10]})",
        "architecture_items": len(drift["architecture"]),
        "emerging_hotspots": len(drift["hotspots"]),
        "signals": len(drift["signals"]),
    }


def _with_pr_context(drift: dict, after: dict, before: dict, meta: dict, history: dict, out: Path,
                     dry_run: bool) -> int:
    root = Path(meta["checkout"])
    slug = meta["repo"]
    files_of = _item_files(after, before)
    taken: Counter = Counter()
    chosen = []
    for item in drift["architecture"] + drift["hotspots"]:
        if taken[item["kind"]] < JUDGED.get(item["kind"], 0):
            taken[item["kind"]] += 1
            chosen.append(item)
    for item in chosen:
        numbers = related_prs(root, drift["cutoff"], files_of(item))
        item["prs"] = [p for p in (pull_request(slug, n) for n in numbers) if p]
    try:
        client = Client(dry_run=dry_run)
    except LLMError:
        return 0
    judge(chosen, meta, drift["before"]["date"], client, repo_symbols(out))
    if not dry_run:
        save_usage(out, "drift", client)
    return sum(1 for item in chosen if "assessment" in item)


def _item_files(after: dict, before: dict):
    by_module: dict[str, list[dict]] = defaultdict(list)
    for n in after["nodes"]:
        by_module[n["module"]].append(n)
    module = {n["id"]: n["module"] for n in after["nodes"]}
    old_edges = {(n["current_path"]) for n in before["nodes"] if n.get("current_path")}

    def hottest(nodes: list[dict]) -> list[str]:
        return [n["id"] for n in sorted(nodes, key=lambda n: (-n["churn"], n["id"]))[:6]]

    def files_of(item: dict) -> list[str]:
        if item["kind"] == "emerging-hotspot":
            return item["nodes"]
        if item["kind"] in ("module-growth", "core-instability"):
            return hottest(by_module.get(item["nodes"][0], []))
        if item["kind"] == "new-dependency":
            src, dst = item["nodes"]
            heavy = Counter(e["source"] for e in after["edges"]
                            if module.get(e["source"]) == src and module.get(e["target"]) == dst)
            return [f for f, _ in sorted(heavy.items(), key=lambda kv: (-kv[1], kv[0]))[:6]]
        if item["kind"] in ("module-cycle", "class-cycle"):
            fresh = [n for n in after["nodes"] if n["id"] not in old_edges and n["module"] in set(item["nodes"])]
            return hottest(fresh or [n for m in item["nodes"] for n in by_module.get(m, [])])
        return []

    return files_of


def _snapshot(meta: dict, graph: dict) -> dict:
    return {
        "sha": meta["sha"],
        "date": meta["commit_date"][:10],
        "files": len(graph["nodes"]),
        "loc": sum(n["loc"] for n in graph["nodes"]),
        "modules": len({n["mapped_module"] for n in graph["nodes"]}),
        "edges": len(graph["edges"]),
    }


def _module_mapper(nodes: list[dict]):
    by_dir: dict[str, Counter] = defaultdict(Counter)
    for n in nodes:
        by_dir[posixpath.dirname(n["id"])][n["module"]] += 1
    best = {d: min(c.items(), key=lambda kv: (-kv[1], kv[0]))[0] for d, c in by_dir.items()}

    def module_of(path: str) -> str | None:
        d = posixpath.dirname(path)
        while d:
            if d in best:
                return best[d]
            d = posixpath.dirname(d)
        return None

    return module_of


def _module_view(graph: dict) -> dict:
    module = {n["id"]: n["mapped_module"] for n in graph["nodes"]}
    stats: dict[str, dict] = defaultdict(lambda: {"files": 0, "loc": 0})
    for n in graph["nodes"]:
        s = stats[n["mapped_module"]]
        s["files"] += 1
        s["loc"] += n["loc"]
    edges: Counter = Counter()
    for e in graph["edges"]:
        a, b = module[e["source"]], module[e["target"]]
        if a != b:
            edges[(a, b)] += e["weight"]
    g = nx.DiGraph()
    g.add_nodes_from(stats)
    g.add_edges_from(edges)
    scc = max((c for c in nx.strongly_connected_components(g)), key=len, default=set())
    for m, s in stats.items():
        s["fan_in"] = g.in_degree(m)
        s["fan_out"] = g.out_degree(m)
        total = s["fan_in"] + s["fan_out"]
        s["instability"] = round(s["fan_out"] / total, 3) if total else 0.0
    return {"stats": dict(stats), "edges": edges, "cycle": scc}


def _item(kind: str, key: str, title: str, verdict: str, facts: list[str], nodes: list[str], metrics: dict) -> dict:
    return {"id": f"{kind}:{key}", "kind": kind, "title": title, "verdict": verdict, "facts": facts,
            "nodes": nodes, "metrics": metrics}


def _architecture(a: dict, b: dict, after: dict, after_findings: list, before_findings: list) -> list[dict]:
    items = []
    grown = sorted(
        ((m, a["stats"][m]["loc"] - b["stats"].get(m, {}).get("loc", 0)) for m in a["stats"]),
        key=lambda kv: (-kv[1], kv[0]),
    )
    for m, delta in grown[:TOP_GROWTH]:
        old = b["stats"].get(m, {}).get("loc", 0)
        new = a["stats"][m]["loc"]
        if old == 0:
            title = f"New module {m}: {new:,} LOC since the cutoff"
            facts = [f"{m} did not exist before; it now has {a['stats'][m]['files']} files and {new:,} LOC",
                     f"used by {a['stats'][m]['fan_in']} modules, depends on {a['stats'][m]['fan_out']}"]
        else:
            growth = f" ({delta / old:+.0%})" if old >= 1000 else ""
            title = f"{m} grew from {old:,} to {new:,} LOC{growth}"
            facts = [f"{m}: {b['stats'][m]['files']} → {a['stats'][m]['files']} files, {old:,} → {new:,} LOC",
                     f"used by {b['stats'][m]['fan_in']} → {a['stats'][m]['fan_in']} modules, "
                     f"depends on {b['stats'][m]['fan_out']} → {a['stats'][m]['fan_out']}"]
        items.append(_item("module-growth", m, title, "neutral", facts, [m],
                           {"loc_before": old, "loc_after": new, "delta": delta}))

    removed = sorted(m for m in b["stats"] if m not in a["stats"] and m != "(removed code)")
    for m in removed:
        items.append(_item("module-removed", m, f"Module {m} no longer exists", "neutral",
                           [f"{m} had {b['stats'][m]['loc']:,} LOC before"], [m], {"loc_before": b["stats"][m]["loc"]}))

    new_edges = sorted(((k, w) for k, w in a["edges"].items() if k not in b["edges"]), key=lambda kv: (-kv[1], kv[0]))
    for (src, dst), w in new_edges[:TOP_EDGES]:
        two_way = (dst, src) in a["edges"]
        verdict = "degradation" if two_way else "neutral"
        facts = [f"{src} → {dst}: {w} imports that did not exist before"]
        if two_way:
            facts.append(f"{dst} → {src} also exists ({a['edges'][(dst, src)]} imports), so this pair now depends on itself")
        items.append(_item("new-dependency", f"{src}>{dst}", f"New dependency {src} → {dst} ({w} imports)",
                           verdict, facts, [src, dst], {"weight": w, "two_way": two_way}))

    gone_edges = sorted(((k, w) for k, w in b["edges"].items() if k not in a["edges"]), key=lambda kv: (-kv[1], kv[0]))
    for (src, dst), w in gone_edges[:TOP_EDGES // 2]:
        items.append(_item("removed-dependency", f"{src}>{dst}", f"Dependency {src} → {dst} removed ({w} imports)",
                           "improvement", [f"{src} imported {dst} {w} times before; it no longer does"],
                           [src, dst], {"weight": w}))

    a_cycle, b_cycle = a["cycle"], b["cycle"]
    joined, left = sorted(a_cycle - b_cycle), sorted(b_cycle - a_cycle)
    verdict = "degradation" if len(a_cycle) > len(b_cycle) else "improvement" if len(a_cycle) < len(b_cycle) else "neutral"
    facts = [f"largest module cycle: {len(b_cycle)} → {len(a_cycle)} modules"]
    if joined:
        facts.append("joined the cycle: " + ", ".join(joined[:8]) + (" …" if len(joined) > 8 else ""))
    if left:
        facts.append("left the cycle: " + ", ".join(left[:8]) + (" …" if len(left) > 8 else ""))
    items.append(_item("module-cycle", "largest", f"Largest module cycle: {len(b_cycle)} → {len(a_cycle)} modules",
                       verdict, facts, sorted(a_cycle), {"before": len(b_cycle), "after": len(a_cycle)}))

    largest = lambda fs: max((f["evidence"]["metrics"]["classes"] for f in fs if f["type"] == "class-cycle"), default=0)
    lb, la = largest(before_findings), largest(after_findings)
    items.append(_item("class-cycle", "largest", f"Largest class cycle: {lb:,} → {la:,} classes",
                       "degradation" if la > lb else "improvement" if la < lb else "neutral",
                       [f"largest strongly connected set of classes: {lb:,} before, {la:,} now"], [],
                       {"before": lb, "after": la}))

    key = sorted(a["stats"], key=lambda m: (-a["stats"][m]["fan_in"], m))[:KEY_MODULES]
    for m in key:
        if m not in b["stats"]:
            continue
        ib, ia = b["stats"][m]["instability"], a["stats"][m]["instability"]
        if abs(ia - ib) < 0.05:
            continue
        verdict = "degradation" if ia > ib else "improvement"
        items.append(_item("core-instability", m, f"Core module {m}: instability {ib:.2f} → {ia:.2f}", verdict,
                           [f"{m} is used by {a['stats'][m]['fan_in']} modules; it now depends on "
                            f"{a['stats'][m]['fan_out']} (was {b['stats'][m]['fan_out']})",
                            "a widely used module that depends on more becomes harder to change safely"
                            if ia > ib else "a widely used module that depends on less is more stable"],
                           [m], {"before": ib, "after": ia}))
    return items


def _emerging_hotspots(after: dict, before: dict) -> list[dict]:
    rank = lambda graph: {n["id"]: i for i, n in enumerate(
        sorted(graph["nodes"], key=lambda n: (-n.get("hotspot_raw", 0), n["id"])), start=1)}
    ra = rank(after)
    rb = {n["current_path"]: r for n, r in ((m, rank(before)[m["id"]]) for m in before["nodes"]) if n["current_path"]}
    nodes = {n["id"]: n for n in after["nodes"]}
    old = {n["current_path"]: n for n in before["nodes"] if n["current_path"]}
    pool = [f for f, r in ra.items() if r <= HOTSPOT_POOL and nodes[f].get("hotspot_raw", 0) > 0]
    rising = sorted(pool, key=lambda f: (-(rb.get(f, len(rb) + 1) - ra[f]), f))[:TOP_HOTSPOTS]
    items = []
    for f in rising:
        n = nodes[f]
        if f in old:
            o = old[f]
            title = f"{n['label']}: hotspot rank {rb[f]:,} → {ra[f]}"
            facts = [f"changes in the year before each snapshot: {o['churn']} → {n['churn']} commits",
                     f"size: {o['loc']:,} → {n['loc']:,} LOC"]
            if o["id"] != f:
                facts.append(f"moved from {o['id']}")
        else:
            title = f"{n['label']}: new file, now hotspot #{ra[f]}"
            facts = [f"did not exist before; {n['loc']:,} LOC changed in {n['churn']} commits in the last year"]
        items.append(_item("emerging-hotspot", f, title, "degradation", facts, [f],
                           {"rank_before": rb.get(f), "rank_after": ra[f], "churn": n["churn"], "loc": n["loc"]}))
    return items


def _auth_signal(before: dict, after: dict) -> list[dict]:
    if "security" not in before or "security" not in after or not after["security"]["endpoints"]:
        return []
    b, a = before["security"], after["security"]
    if a["convention"] == "code":
        verdict = "neutral"
        title = f"Endpoints: {b['endpoints']:,} → {a['endpoints']:,}, authorization checked in code"
    else:
        before_open, after_open = b["undeclared"] / b["endpoints"], a["undeclared"] / a["endpoints"]
        verdict = ("degradation" if after_open > before_open + 0.005 else
                   "improvement" if after_open < before_open - 0.005 else "neutral")
        title = f"Endpoints with no declared authorization: {before_open:.1%} → {after_open:.1%}"
    return [{
        "id": "signal:endpoint-auth", "kind": "signal", "title": title, "verdict": verdict,
        "facts": [
            f"before: {b['annotated']:,} of {b['endpoints']:,} endpoints annotated, {b['undeclared']:,} with "
            f"no annotation and no recognised check",
            f"now: {a['annotated']:,} of {a['endpoints']:,} endpoints annotated, {a['undeclared']:,} with "
            f"no annotation and no recognised check",
        ],
        "nodes": [],
        "metrics": {"before": round(b["undeclared"] / b["endpoints"], 4) if b["endpoints"] else 0.0,
                    "after": round(a["undeclared"] / a["endpoints"], 4),
                    "annotated_before": b["annotated_share"], "annotated_after": a["annotated_share"]},
    }]


def _doc_signal(before: dict, after: dict) -> list[dict]:
    if "documentation" not in before or "documentation" not in after:
        return []
    b, a = before["documentation"]["core"], after["documentation"]["core"]
    verdict = ("improvement" if a["method_share"] > b["method_share"] + 0.02 else
               "degradation" if a["method_share"] < b["method_share"] - 0.02 else "neutral")
    return [{
        "id": "signal:core-doc-coverage", "kind": "signal",
        "title": f"Documented public methods in the most-used classes: {b['method_share']:.1%} → {a['method_share']:.1%}",
        "verdict": verdict,
        "facts": [
            f"before: {b['documented_methods']:,} of {b['methods']:,} methods in {b['classes']:,} classes",
            f"now: {a['documented_methods']:,} of {a['methods']:,} methods in {a['classes']:,} classes",
            f"most-used = {after['documentation']['core_rule']}",
        ],
        "nodes": [],
        "metrics": {"before": b["method_share"], "after": a["method_share"]},
    }]


def _duplication_signal(out: Path, before_dir: Path, history: dict) -> list[dict]:
    if not (out / "duplication.json").is_file() or not (before_dir / "duplication.json").is_file():
        return []
    a, b = read_json(out / "duplication.json"), read_json(before_dir / "duplication.json")
    cutoff = history["window"]["ai_era_cutoff"]
    first = {f: v.get("first", "") for f, v in history["files"].items()}
    new_clones = [c for c in a["clones"] if max(first.get(c["a"]["file"], ""), first.get(c["b"]["file"], "")) >= cutoff]
    verdict = "degradation" if a["share"] > b["share"] * 1.1 else "improvement" if a["share"] < b["share"] * 0.9 else "neutral"
    return [{
        "id": "signal:duplication", "kind": "signal",
        "title": f"Duplicated code: {b['share']:.1%} → {a['share']:.1%}",
        "verdict": verdict,
        "facts": [
            f"{b['duplicated_lines']:,} of {b['normalized_lines']:,} lines before, "
            f"{a['duplicated_lines']:,} of {a['normalized_lines']:,} now",
            f"{len(new_clones)} of {len(a['clones'])} current clones involve a file created after {cutoff}",
        ],
        "nodes": [],
        "metrics": {"before": b["share"], "after": a["share"], "new_clones": len(new_clones)},
    }]


def _signals(history: dict, after: dict, meta: dict) -> list[dict]:
    cutoff = history["window"]["ai_era_cutoff"]
    before = [m for m in history["monthly"] if m["month"] < cutoff[:7]][-WINDOW_MONTHS:]
    since = [m for m in history["monthly"] if m["month"] >= cutoff[:7]]
    if not before or not since:
        return []

    def avg(rows, key):
        return sum(r[key] for r in rows) / len(rows)

    def ratio(rows, a, b):
        total = sum(r[b] for r in rows)
        return sum(r[a] for r in rows) / total if total else 0.0

    rows = [
        ("commits-per-month", "Commits per month", avg(before, "commits"), avg(since, "commits"), "neutral", "{:,.0f}"),
        ("code-added-per-month", "Code lines added per month", avg(before, "code_added"), avg(since, "code_added"),
         "neutral", "{:,.0f}"),
        ("commit-size-p90", "Commit size, 90th percentile (lines)", avg(before, "p90_commit_lines"),
         avg(since, "p90_commit_lines"), "risk-if-up", "{:,.0f}"),
        ("large-commits", "Commits over 1,000 lines per month", avg(before, "large_commits"), avg(since, "large_commits"),
         "risk-if-up", "{:,.1f}"),
        ("test-ratio", "Test lines added per code line", ratio(before, "test_added", "code_added"),
         ratio(since, "test_added", "code_added"), "good-if-up", "{:.2f}"),
        ("ai-share", "Commits naming an AI tool", ratio(before, "ai_commits", "commits"), ratio(since, "ai_commits", "commits"),
         "neutral", "{:.1%}"),
        ("fix-share", "Commits that fix bugs (by message)", ratio(before, "fix_commits", "commits"),
         ratio(since, "fix_commits", "commits"), "risk-if-up", "{:.1%}"),
    ]
    items = []
    for key, label, b, a, rule, fmt in rows:
        change = (a - b) / b if b else None
        if rule == "risk-if-up":
            verdict = "degradation" if a > b * 1.1 else "improvement" if a < b * 0.9 else "neutral"
        elif rule == "good-if-up":
            verdict = "improvement" if a > b * 1.1 else "degradation" if a < b * 0.9 else "neutral"
        else:
            verdict = "neutral"
        facts = [f"{len(before)} months before {cutoff}: {fmt.format(b)}; {len(since)} months since: {fmt.format(a)}"]
        items.append({"id": f"signal:{key}", "kind": "signal", "title": f"{label}: {fmt.format(b)} → {fmt.format(a)}",
                      "verdict": verdict, "facts": facts, "nodes": [],
                      "metrics": {"before": round(b, 4), "after": round(a, 4),
                                  "change": round(change, 4) if change is not None else None}})

    locs = sorted(n["loc"] for n in after["nodes"])
    threshold = locs[int(NEW_FILE_PERCENTILE * (len(locs) - 1))] if locs else 0
    files = history["files"]
    big_new = sorted(
        (n for n in after["nodes"] if n["loc"] >= threshold and files.get(n["id"], {}).get("first", "") >= cutoff),
        key=lambda n: (-n["loc"], n["id"]),
    )
    big_old = [n for n in after["nodes"] if n["loc"] >= threshold and files.get(n["id"], {}).get("first", "") < cutoff]
    if big_new:
        items.append({
            "id": "signal:large-new-files", "kind": "signal",
            "title": f"{len(big_new)} of the {len(big_new) + len(big_old)} largest files (≥ {threshold:,} LOC) were created after {cutoff}",
            "verdict": "neutral",
            "facts": ["largest new ones: " + ", ".join(f"{n['label']} ({n['loc']:,})" for n in big_new[:5])],
            "nodes": [n["id"] for n in big_new[:20]],
            "metrics": {"threshold": threshold, "new": len(big_new), "older": len(big_old)},
        })
    return items
