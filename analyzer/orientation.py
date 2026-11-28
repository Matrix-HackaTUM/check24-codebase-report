from collections import Counter

CORE_INSTABILITY = 0.5
LISTED = 4


def build(graph: dict, endpoints: list[dict]) -> list[dict]:
    info = {lang["lang"]: lang for lang in graph.get("languages", [])}
    module_of = {n["id"]: n["module"] for n in graph["nodes"]}
    web = Counter(module_of[e["file"]] for e in endpoints if e["file"] in module_of)
    langs = Counter()
    for m in graph["modules"]:
        langs[m["lang"]] += m["loc"]
    out = []
    for lang, _ in sorted(langs.items(), key=lambda kv: (-kv[1], kv[0])):
        modules = [m for m in graph["modules"] if m["lang"] == lang]
        names = {m["id"] for m in modules}
        core = sorted(
            (m for m in modules if m["instability"] <= CORE_INSTABILITY and m["fan_in"] >= 2),
            key=lambda m: (-m["fan_in"], m["id"]),
        )[:LISTED]
        core_ids = {m["id"] for m in core}
        largest = sorted((m for m in modules if m["id"] not in core_ids), key=lambda m: (-m["loc"], m["id"]))[:LISTED]
        busiest = sorted((m for m in modules if m["churn"]), key=lambda m: (-m["churn"], m["id"]))[:3]
        links = sorted(
            (e for e in graph["module_edges"] if e["source"] in names and e["target"] in names),
            key=lambda e: (-e["weight"], e["source"], e["target"]),
        )[:3]
        entry = [{"id": m, "endpoints": c} for m, c in sorted(web.items(), key=lambda kv: (-kv[1], kv[0])) if m in names][:3]
        out.append({
            "lang": lang,
            "name": info.get(lang, {}).get("name", lang),
            "precision": info.get(lang, {}).get("precision", "precise"),
            "modules": len(modules),
            "files": sum(m["files"] for m in modules),
            "loc": sum(m["loc"] for m in modules),
            "core": [_module(m, "fan_in", "instability") for m in core],
            "largest": [_module(m, "loc", "files") for m in largest],
            "busiest": [_module(m, "churn") for m in busiest],
            "links": [{"source": e["source"], "target": e["target"], "imports": e["weight"],
                       "files": e.get("file_edges", 0)} for e in links],
            "endpoints": entry,
        })
    return out


def _module(m: dict, *keys: str) -> dict:
    return {"id": m["id"], "description": m.get("description") or "", **{k: m[k] for k in keys}}
