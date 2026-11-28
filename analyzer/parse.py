import json
import os
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from analyzer import generic
from analyzer.common import git, load_meta, read_json, write_json
from analyzer.parsers import parse_file
from analyzer.resolve import JavaResolver, TsResolver
from analyzer.templates import TemplateIndex, companions, template_edges

PARSER_VERSION = 15
CACHE_DIR = Path("cache/parse") / f"v{PARSER_VERSION}"


def language_of(path: str, scc_language: str) -> str | None:
    if path.endswith(".java"):
        return "java"
    if path.endswith((".ts", ".tsx")):
        return None if path.endswith(".d.ts") else "ts"
    return generic.language_key(scc_language)


def run(out: Path, jobs: int | None = None) -> dict:
    meta = load_meta(out)
    root = Path(meta["checkout"])
    blobs = _blob_map(root, meta["sha"])
    inventory = read_json(out / "inventory.json")
    lang_of = {f["file"]: language_of(f["file"], f["language"]) for f in inventory["files"] if f["file"] in blobs}
    lang_of = {f: lang for f, lang in lang_of.items() if lang}
    files = sorted(lang_of)

    parsed, hits = _load_cached(files, blobs, lang_of)
    misses = [f for f in files if f not in parsed]
    if misses:
        work = [(f, str(root / f), lang_of[f]) for f in misses]
        with ProcessPoolExecutor(max_workers=jobs or os.cpu_count()) as pool:
            for rel, result in pool.map(parse_file, work, chunksize=32):
                parsed[rel] = result
                _store_cache(blobs[rel], lang_of[rel], result)

    repo_paths = set(blobs)
    java = {f: parsed[f] for f in files if lang_of[f] == "java"}
    ts = {f: parsed[f] for f in files if lang_of[f] == "ts"}
    other = {f: parsed[f] for f in files if lang_of[f] not in ("java", "ts")}
    references = generic.reference_edges(other, lang_of)
    java_resolver = JavaResolver(java, repo_paths)
    ts_resolver = TsResolver(root, set(ts), repo_paths)

    type_names = {f: [t["name"] for t in parsed[f]["types"] if "." not in t["name"]] for f in files}
    template_index = TemplateIndex(ts)
    records = []
    for f in files:
        info = parsed[f]
        lang = lang_of[f]
        if lang == "java":
            edges = java_resolver.resolve(f, info)
        elif lang == "ts":
            edges = ts_resolver.resolve(f, info) + template_edges(f, info["types"], template_index, root, repo_paths)
        else:
            edges = references[f]
        record = {"file": f, "lang": lang, "types": info["types"], "imports": edges,
                  "functions": info.get("functions", []),
                  "relations": _relations(f, info["types"], edges, type_names)}
        if lang == "java":
            record["package"] = info["package"]
        elif info.get("markers"):
            record["markers"] = info["markers"]
        if lang == "ts":
            parts = companions(f, info["types"], repo_paths)
            if parts:
                record["companions"] = parts
        records.append(record)
    write_json(out / "parse.json", {"files": records}, compact=True)
    return _summary(records, hits, len(misses))


RELATION_FIELDS = (("extends", "extends"), ("implements", "implements"), ("injects", "injects"), ("fields", "field"))
KIND_ORDER = ("extends", "implements", "injects", "field", "template", "uses", "type")


def _relations(file: str, types: list[dict], edges: list[dict], type_names: dict[str, list[str]]) -> dict[str, list[str]]:
    name_map: dict[str, str] = {}
    base: dict[str, set] = {}
    for e in edges:
        target = e.get("target")
        if e["status"] != "internal" or not target or target == file:
            continue
        for name in e.get("names", []):
            name_map[name] = target
        for name in type_names.get(target, []):
            name_map.setdefault(name, target)
        if e["kind"] == "template":
            base.setdefault(target, set()).add("template")
            continue
        base.setdefault(target, set()).add("type" if e.get("type_only") else "uses")

    specific: dict[str, set] = {}
    for t in types:
        for field, kind in RELATION_FIELDS:
            for name in t.get(field, []):
                target = name_map.get(name)
                if target and target != file and target in base:
                    specific.setdefault(target, set()).add(kind)

    relations = {}
    for target, kinds in base.items():
        found = specific.get(target)
        if not found:
            found = kinds - {"type"} if len(kinds) > 1 else kinds
        relations[target] = sorted(found, key=KIND_ORDER.index)
    return dict(sorted(relations.items()))


def _blob_map(root: Path, sha: str) -> dict[str, str]:
    blobs = {}
    for entry in git(root, "ls-tree", "-r", "-z", sha).split("\0"):
        if not entry:
            continue
        info, path = entry.split("\t", 1)
        _, kind, blob = info.split()
        if kind == "blob":
            blobs[path] = blob
    return blobs


def _cache_path(blob: str, lang: str) -> Path:
    return CACHE_DIR / blob[:2] / f"{blob}.{lang}.json"


def _load_cached(files: list[str], blobs: dict[str, str], lang_of: dict[str, str]) -> tuple[dict, int]:
    parsed = {}
    for f in files:
        path = _cache_path(blobs[f], lang_of[f])
        if path.is_file():
            parsed[f] = json.loads(path.read_text())
    return parsed, len(parsed)


def _store_cache(blob: str, lang: str, result: dict) -> None:
    path = _cache_path(blob, lang)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, separators=(",", ":")))


def _summary(records: list[dict], hits: int, misses: int) -> dict:
    by_lang = Counter(r["lang"] for r in records)
    relation_kinds = Counter(k for r in records for kinds in r["relations"].values() for k in kinds)
    status = Counter((r["lang"], i["status"]) for r in records for i in r["imports"])
    unresolved_ts = Counter()
    example = {}
    for r in records:
        if r["lang"] != "ts":
            continue
        for i in r["imports"]:
            if i["status"] == "unresolved":
                unresolved_ts[i["spec"]] += 1
                example.setdefault(i["spec"], f"{r['file']}:{i['line']}")
    top = sorted(unresolved_ts.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
    return {
        "files": {lang: f"{n} ({generic.precision(lang)})" for lang, n in sorted(by_lang.items())},
        "cache": {"hits": hits, "parsed": misses},
        "types": sum(len(r["types"]) for r in records),
        "imports": sum(len(r["imports"]) for r in records),
        "relation_kinds": dict(sorted(relation_kinds.items())),
        "import_status": {f"{lang}/{s}": n for (lang, s), n in sorted(status.items())},
        "unresolved_ts": sum(unresolved_ts.values()),
        "unresolved_ts_sample": [{"spec": s, "count": n, "example": example[s]} for s, n in top],
    }
