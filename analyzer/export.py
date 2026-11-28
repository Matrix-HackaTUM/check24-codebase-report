import re
from collections import Counter, defaultdict
from pathlib import Path

from analyzer import orientation, snippets
from analyzer.common import CODE_FILE, MODULE_PREFIX, load_meta, read_json, write_json

TOP_MODULES = 15
SNAPSHOT_SUFFIX = "-before"
MORE_FINDINGS = 20
MAX_LOCATIONS = 3
SEVERITY_LABEL = {"high": "HIGH", "medium": "MEDIUM", "low": "LOW"}
TYPE_LABEL = {
    "module-cycle": "Module cycle",
    "class-cycle": "Class cycle",
    "god-class": "God class",
    "hotspot": "Hotspot",
    "layer-violation": "Layer violation",
    "duplication": "Duplication",
    "endpoint-auth": "Endpoint authorization",
}


def run(out: Path) -> dict:
    meta = load_meta(out)
    graph = read_json(out / "graph.json")
    findings = read_json(out / "findings.json")
    history = read_json(out / "history.json")

    treemap = _treemap(graph)
    write_json(out / "treemap.json", treemap)
    endpoints = read_json(out / "endpoints.json") if (out / "endpoints.json").exists() else []
    orient = orientation.build(graph, endpoints)
    write_json(out / "orientation.json", orient)
    code = snippets.build(Path(meta["checkout"]), meta["sha"], findings)
    write_json(out / "snippets.json", code, compact=True)
    usage = read_json(out / "usage.json") if (out / "usage.json").exists() else None
    drift = read_json(out / "drift.json") if (out / "drift.json").exists() else None
    dup = read_json(out / "duplication.json") if (out / "duplication.json").exists() else None
    brief = read_json(out / "summary.json") if (out / "summary.json").exists() else None
    report = _report(meta, graph, findings, history, usage, drift, dup, orient, brief)
    (out / "report.md").write_text(report)
    index = _write_index(out.parent)
    return {
        "treemap_modules": len(treemap),
        "report_lines": report.count("\n"),
        "snippets": sum(len(v) for v in code.values()),
        "index_repos": index,
    }


def _treemap(graph: dict) -> list[dict]:
    by_module = defaultdict(list)
    for n in graph["nodes"]:
        by_module[n["module"]].append({
            "file": n["id"],
            "label": n["label"],
            "loc": n["loc"],
            "hotspot": n["hotspot"],
            "churn": n["churn"],
        })
    modules = {m["id"]: m for m in graph["modules"]}
    return [
        {
            "module": name,
            "lang": modules[name]["lang"],
            "loc": modules[name]["loc"],
            "hotspot": modules[name]["hotspot"],
            "children": sorted(children, key=lambda c: c["file"]),
        }
        for name, children in sorted(by_module.items())
    ]


def _auth_line(graph: dict) -> str:
    sec = graph.get("security")
    if not sec or not sec["endpoints"]:
        return ""
    if sec["convention"] == "code":
        return f" · {sec['endpoints']:,} endpoints, authorization checked in code (no annotation convention)"
    return f" · {sec['annotated']:,} of {sec['endpoints']:,} endpoints declare authorization"


def _doc_line(graph: dict) -> str:
    doc = graph.get("documentation")
    if not doc:
        return ""
    core = doc["core"]
    return (f" · {core['method_share']:.0%} of public methods documented in the {core['classes']:,} most-used classes"
            f" ({doc['all']['method_share']:.0%} overall)")


def _report(meta: dict, graph: dict, findings: list[dict], history: dict, usage: dict | None,
            drift: dict | None = None, dup: dict | None = None, orient: list[dict] | None = None,
            brief: dict | None = None) -> str:
    repo, sha, url = meta["repo"], meta["sha"], meta.get("url")
    stats = meta["stats"]
    commit = f"[`{sha[:10]}`]({url}/commit/{sha})" if url else f"`{sha[:10]}`"
    headline = [f for f in findings if f["headline"]]
    rest = [f for f in findings if not f["headline"]]

    lines = [
        f"# Code quality report: {repo}",
        "",
        f"Commit {commit} from {meta['commit_date'][:10]} · {stats['files']:,} files · "
        f"{stats['loc']:,} lines of code · {stats['modules']} modules · {stats['edges']:,} dependencies"
        + (f" · {dup['share']:.1%} duplicated code ({len(dup['clones'])} clones)" if dup else "")
        + _doc_line(graph)
        + _auth_line(graph),
        "",
        "Findings come from static analysis and git history and are ranked by severity, size and recent change "
        "activity. Only the assessment paragraphs are written by an LLM, from the facts and code lines shown.",
        "",
    ]
    lines += _summary_section(brief)
    lines += [
        "## Fix first",
        "",
    ]
    for f in headline:
        lines += _finding_section(f, meta.get("permalink_base"))

    lines += _orientation_section(orient or [])
    lines += _modules_section(graph)
    lines += _history_section(history)
    lines += _drift_section(drift)

    lines += ["## More findings", ""]
    counts = Counter(f["type"] for f in rest)
    lines.append(", ".join(f"{n} × {TYPE_LABEL.get(t, t)}" for t, n in sorted(counts.items())) + ".")
    lines += ["", "| # | Severity | Type | Finding | Where |", "|---|---|---|---|---|"]
    for f in rest[:MORE_FINDINGS]:
        loc = f["locations"][0] if f["locations"] else None
        where = _link(loc) if loc else ""
        lines.append(
            f"| {f['rank']} | {SEVERITY_LABEL[f['severity']]} | {TYPE_LABEL.get(f['type'], f['type'])} | "
            f"{_escape(f['title'])} | {where} |"
        )
    if len(rest) > MORE_FINDINGS:
        lines += ["", f"{len(rest) - MORE_FINDINGS} more in `findings.json`."]
    lines += _usage_section(usage)
    lines += [
        "",
        "## How this was produced",
        "",
        "- Inventory: `scc` per file; tests, generated code, vendored and build output, assets and docs excluded.",
        "- Dependencies: " + _dependency_method(graph),
        "- LLM text: an assessment per medium or high finding (its facts and at most 60 code lines), the summary "
        "in In short (measured facts only) and one sentence per module (class names, roles and dependencies only).",
        "- History: one `git log --numstat` pass, renames followed.",
        "- Score: severity weight × (1 + ln(1 + LOC/1000)) × (1 + ln(1 + recent commits/10)); "
        "the top 10 holds only high or medium findings, at most 2 module cycles, 2 layer violations and 3 of "
        "each other type.",
        "- Every number in an assessment is checked against the facts and code lines the model was given; "
        "any that are not found are listed under the assessment. Cited lines are checked the same way.",
        "- Rerunning on the same commit gives the same report.",
        "",
    ]
    return "\n".join(lines)


def _summary_section(brief: dict | None) -> list[str]:
    if not brief or not brief.get("text"):
        return []
    checks = [f"{brief['numbers_checked']} numbers" if brief["numbers_checked"] else "",
              f"{brief['symbols_checked']} names" if brief["symbols_checked"] else ""]
    checked = " and ".join(c for c in checks if c)
    problems = brief["unverified_numbers"] + brief["unverified_symbols"]
    note = (f"not found in the facts: {', '.join(problems)}" if problems
            else f"{checked} checked against the facts" if checked else "no numbers or names to check")
    return [
        "## In short",
        "",
        _code_modules(_escape(brief["text"])),
        "",
        f"Written by {brief['model']} from the measured facts in this report; {note}.",
        "",
    ]


def _dependency_method(graph: dict) -> str:
    by = defaultdict(list)
    for lang in graph.get("languages", []):
        by[lang["precision"]].append(lang["name"])
    parts = []
    if by["precise"]:
        parts.append(f"{' and '.join(by['precise'])} imports parsed with tree-sitter and resolved to files")
    if by["names"]:
        parts.append(f"{', '.join(by['names'])} matched by unique class and function names")
    if by["files"]:
        parts.append(f"{', '.join(by['files'])} not analysed (sizes and history only)")
    return "; ".join(parts) + "."


def _finding_section(f: dict, base: str | None) -> list[str]:
    lines = [
        f"### {f['rank']}. {_escape(f['title'])}",
        "",
        f"**{SEVERITY_LABEL[f['severity']]}** · {TYPE_LABEL.get(f['type'], f['type'])} · score {f['score']:.1f}",
        "",
    ]
    lines += [f"- {_code_modules(_escape(fact))}" for fact in f["evidence"]["facts"]]
    lines.append("")
    if f.get("llm_assessment"):
        text = _link_code_refs(_escape(f["llm_assessment"]), base)
        lines.append(f"> **Assessment ({f.get('llm_model') or 'LLM'}):** {text}")
        lines += [">", f"> {check_summary(f)}"]
        if f.get("llm_citations"):
            lines += [">", "> Cited: " + ", ".join(_link(c) for c in f["llm_citations"])]
        lines.append("")
    if f["locations"]:
        lines.append("Code: " + ", ".join(_link(loc) for loc in f["locations"][:MAX_LOCATIONS]))
        if len(f["locations"]) > MAX_LOCATIONS:
            lines[-1] += f" and {len(f['locations']) - MAX_LOCATIONS} more"
        lines.append("")
    return lines


def _modules_section(graph: dict) -> list[str]:
    modules = sorted(graph["modules"], key=lambda m: (-m["loc"], m["id"]))
    lines = [
        "## Main modules",
        "",
        f"The {min(TOP_MODULES, len(modules))} largest of {len(modules)} modules. Depends on / used by count other "
        "modules; instability is depends-on / (depends-on + used-by), 0 = stable core, 1 = leaf. Documented is the "
        "share of public methods with a doc comment (overrides and lifecycle hooks not counted).",
        "",
        "| Module | What it does | Files | LOC | Depends on | Used by | Instability | Commits (12 mo) | Documented |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for m in modules[:TOP_MODULES]:
        lines.append(
            f"| `{m['id']}` | {_escape(m.get('description') or '')} | {m['files']:,} | {m['loc']:,} | "
            f"{m['fan_out']} | {m['fan_in']} | {m['instability']:.2f} | {m['churn']:,} | "
            f"{'' if m.get('doc_coverage') is None else format(m['doc_coverage'], '.0%')} |"
        )
    lines += ["", "Module descriptions are written by an LLM from class names, roles and dependencies only."]
    lines.append("")
    return lines


def _history_section(history: dict) -> list[str]:
    cutoff = history["window"]["ai_era_cutoff"][:7]
    before = [m for m in history["monthly"] if m["month"] < cutoff][-24:]
    after = [m for m in history["monthly"] if m["month"] >= cutoff]
    if not before or not after:
        return []

    def avg(rows, key):
        return sum(r[key] for r in rows) / len(rows)

    rows = [
        ("Commits per month", "commits", "{:,.0f}"),
        ("Code lines added per month", "code_added", "{:,.0f}"),
        ("Test lines added per month", "test_added", "{:,.0f}"),
        ("Commit size, 90th percentile (lines)", "p90_commit_lines", "{:,.0f}"),
        ("Commits over 1,000 lines per month", "large_commits", "{:,.1f}"),
    ]
    ai = history["ai"]
    lines = [
        "## Change activity",
        "",
        f"Monthly averages for the 24 months before {history['window']['ai_era_cutoff']} and the "
        f"{len(after)} months since. Details and drift analysis on the bonus page.",
        "",
        "| | Before | Since |",
        "|---|---:|---:|",
    ]
    for label, key, fmt in rows:
        lines.append(f"| {label} | {fmt.format(avg(before, key))} | {fmt.format(avg(after, key))} |")
    tools = ", ".join(f"{t} {n}" for t, n in sorted(ai["by_tool"].items(), key=lambda kv: (-kv[1], kv[0])))
    lines += [
        "",
        f"{len(ai['attributed_commits'])} of {history['commits']:,} commits name an AI tool in their metadata"
        f"{f' ({tools})' if tools else ''}. That is a lower bound: most AI-assisted commits carry no marker.",
    ]
    if ai["instruction_files"]:
        first = ai["instruction_files"][0]
        lines.append(
            f"Agent instruction files: {len(ai['instruction_files'])}, the first (`{first['path']}`) "
            f"added {first['first_date']}."
        )
    lines.append("")
    return lines


CODE_REF = re.compile(r"\(?((?=[\w./-]*/)" + CODE_FILE + r"):(\d+)(?:\s*[-–]\s*(\d+))?\)?")
MODULE_ID = re.compile(r"(?<![\w`/])(" + MODULE_PREFIX + r"/[\w.()/-]*[\w)])")


def _link_code_refs(text: str, base: str | None) -> str:
    def repl(m: re.Match) -> str:
        path, start, end = m.group(1), int(m.group(2)), int(m.group(3) or m.group(2))
        lines = f"{start}" if start == end else f"{start}-{end}"
        label = f"`{path.rsplit('/', 1)[-1]}:{lines}`"
        if not base:
            return label
        anchor = f"#L{start}" if start == end else f"#L{start}-L{end}"
        return f"[{label}]({base}{path}{anchor})"
    return CODE_REF.sub(repl, text)


def _orientation_section(orient: list[dict]) -> list[str]:
    if not orient:
        return []
    lines = [
        "## Start here",
        "",
        "Where a newcomer should look first, per language. Core modules are used by the most other modules "
        "and depend on few themselves (instability ≤ 0.5).",
        "",
    ]
    for o in orient:
        lines += [f"**{o.get('name', o['lang'])}**: {o['modules']} modules, {o['files']:,} files, "
                  f"{o['loc']:,} lines of code" + PRECISION_NOTE.get(o.get("precision", "precise"), ""), ""]
        if o["core"]:
            lines.append("- Core, used by the most other modules:")
            lines += [f"  - `{m['id']}`, used by {m['fan_in']} modules{_what(m)}" for m in o["core"]]
        if o["largest"]:
            lines.append("- Largest feature modules:")
            lines += [f"  - `{m['id']}`, {m['loc']:,} LOC{_what(m)}" for m in o["largest"]]
        if o["endpoints"]:
            lines.append("- Web API: " + ", ".join(f"`{m['id']}` ({m['endpoints']} endpoints)" for m in o["endpoints"]))
        if o["busiest"]:
            lines.append("- Most changed in the last year: "
                         + ", ".join(f"`{m['id']}` ({m['churn']:,} file changes)" for m in o["busiest"]))
        if o["links"]:
            lines.append("- Strongest connections: " + ", ".join(
                f"`{e['source']}` → `{e['target']}` ({e['imports']:,} imports)" for e in o["links"]))
        lines.append("")
    return lines


def _what(m: dict) -> str:
    return f": {_escape(m['description'])}" if m.get("description") else ""


PRECISION_NOTE = {
    "names": " (dependencies matched by unique class and function names, not by resolving imports)",
    "files": " (no parser for this language: sizes and change history only, no dependencies)",
}


def _code_modules(text: str) -> str:
    return MODULE_ID.sub(r"`\1`", text)


def check_summary(f: dict) -> str:
    cited = len(f.get("llm_citations") or [])
    dropped = f.get("llm_dropped_citations") or 0
    checked = f.get("llm_numbers_checked", 0)
    unverified = f.get("llm_unverified_numbers") or []
    parts = [f"{cited} cited {'line range exists' if cited == 1 else 'line ranges exist'} in the code it was shown"]
    if dropped:
        parts.append(f"{dropped} citation{'s' if dropped != 1 else ''} outside that code removed")
    symbols = f.get("llm_symbols_checked", 0)
    bad_symbols = f.get("llm_unverified_symbols") or []
    if bad_symbols:
        parts.append(f"{len(bad_symbols)} of {symbols} names not found in the repository: {', '.join(bad_symbols)}")
    elif symbols:
        parts.append(f"all {symbols} named classes and members exist" if symbols > 1 else "the named class exists")
    if not checked:
        parts.append("no numbers to check")
    elif unverified:
        parts.append(f"{len(unverified)} of {checked} numbers not found in the facts: {', '.join(unverified)}")
    else:
        parts.append(f"all {checked} numbers found in the facts or code" if checked > 1 else
                     "1 number, found in the facts or code")
    return "Checked: " + "; ".join(parts) + "."


VERDICT = {"improvement": "Improvement", "degradation": "Degradation", "neutral": "Neutral", "unclear": "Unclear"}


def _drift_section(drift: dict | None) -> list[str]:
    if not drift:
        return []
    b, a = drift["before"], drift["after"]
    lines = [
        f"## Before and after {drift['cutoff']}",
        "",
        f"Same analysis on `{b['sha'][:7]}` ({b['date']}) and `{a['sha'][:7]}` ({a['date']}): "
        f"{b['loc']:,} → {a['loc']:,} lines of code, {b['modules']} → {a['modules']} modules, "
        f"{b['edges']:,} → {a['edges']:,} dependencies. Signals, not proof; code is described as changed since the "
        "cutoff, never as written by AI.",
        "",
        "| Change | Measured | Against the pull requests' goals |",
        "|---|---|---|",
    ]
    for item in drift["architecture"] + drift["hotspots"] + drift["signals"]:
        judged = item.get("assessment")
        prs = ", ".join(f"[#{p['number']}]({p['html_url']})" for p in item.get("prs", []))
        verdict = ""
        if judged:
            verdict = f"**{VERDICT.get(judged['verdict'], judged['verdict'])}**: {_escape(judged['reason'])}"
            if prs:
                verdict += f" ({prs})"
        lines.append(f"| {_code_modules(_escape(item['title']))} | {VERDICT.get(item['verdict'], item['verdict'])} | {verdict} |")
    lines.append("")
    return lines


def _usage_section(usage: dict | None) -> list[str]:
    if not usage:
        return []
    rows = [("Finding assessments (medium and high)", usage.get("judge")), ("Module descriptions", usage.get("describe")),
            ("Before/after verdicts", usage.get("drift")), ("Executive summary", usage.get("summary")),
            ("Total", usage.get("total"))]
    lines = [
        "",
        "## LLM usage for this analysis",
        "",
        f"Model `{usage.get('model')}` through the CHECK24 hackathon LLM gateway, which also prices the requests. "
        "Everything else above is computed without an LLM.",
        "",
        "| Step | Requests | Input tokens | Output tokens (reasoning) | Cost |",
        "|---|---:|---:|---:|---:|",
    ]
    for label, u in rows:
        if u:
            lines.append(f"| {label} | {u['requests']} | {u['prompt_tokens']:,} | {u['completion_tokens']:,} "
                         f"({u['reasoning_tokens']:,}) | ${u['cost_usd']:.4f} |")
    lines += ["", "Answers are cached per request, so rerunning the same commit makes no new calls."]
    return lines


def _link(loc: dict) -> str:
    name = loc["file"].rsplit("/", 1)[-1]
    span = f"{loc['start_line']}" if loc["start_line"] == loc["end_line"] else f"{loc['start_line']}-{loc['end_line']}"
    text = f"`{name}:{span}`"
    return f"[{text}]({loc['permalink']})" if loc.get("permalink") else text


def _escape(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


KINDS = (("module-cycle", "class-cycle"), ("hotspot", "god-class"), ("layer-violation", "duplication"))


def _top_per_kind(findings: list[dict], count: int = 3) -> list[dict]:
    headline = [f for f in findings if f["headline"]] or findings
    picked = [next((f for f in headline if f["type"] in kinds), None) for kinds in KINDS]
    picked = [f for f in picked if f]
    for f in headline:
        if len(picked) >= count:
            break
        if f not in picked:
            picked.append(f)
    return sorted(picked[:count], key=lambda f: f["rank"])


def _signals(findings: list[dict], history: dict) -> dict:
    module_cycles = [f for f in findings if f["type"] == "module-cycle"]
    class_cycles = [f for f in findings if f["type"] == "class-cycle"]
    hottest = next((f for f in findings if f["type"] in ("hotspot", "god-class")), None)
    largest = max(module_cycles, key=lambda f: (f["evidence"]["metrics"]["modules"], f["id"]), default=None)
    ai = history["ai"]
    return {
        "largest_module_cycle": largest["title"] if largest else None,
        "largest_class_cycle": max((f["evidence"]["metrics"]["classes"] for f in class_cycles), default=0),
        "class_cycles": len(class_cycles),
        "god_classes": sum(f["type"] == "god-class" for f in findings),
        "hottest": hottest["title"] if hottest else None,
        "commits": history["commits"],
        "ai_commits": len(ai["attributed_commits"]),
        "first_agent_file": ai["instruction_files"][0]["first_date"] if ai["instruction_files"] else None,
    }


INDEX_MODULES = 40


def _brief(f: dict) -> dict:
    return {"id": f["id"], "rank": f["rank"], "severity": f["severity"], "type": f["type"], "title": f["title"]}


def _drift_tally(folder: Path) -> dict | None:
    if not (folder / "drift.json").exists():
        return None
    drift = read_json(folder / "drift.json")
    items = drift["architecture"] + drift["hotspots"] + drift["signals"]
    counts = Counter(i["verdict"] for i in items)
    return {"cutoff": drift["cutoff"], **{v: counts.get(v, 0) for v in ("improvement", "degradation", "neutral", "unclear")}}


def _write_index(out_root: Path) -> int:
    repos = []
    for meta_path in sorted(out_root.glob("*/meta.json")):
        folder = meta_path.parent
        if not (folder / "findings.json").exists() or folder.name.endswith(SNAPSHOT_SUFFIX):
            continue
        meta = read_json(meta_path)
        findings = read_json(folder / "findings.json")
        history = read_json(folder / "history.json")
        usage = read_json(folder / "usage.json") if (folder / "usage.json").exists() else {}
        dup = read_json(folder / "duplication.json") if (folder / "duplication.json").exists() else None
        graph_json = read_json(folder / "graph.json")
        doc = graph_json.get("documentation")
        graph_security = graph_json.get("security")
        repos.append({
            "name": folder.name,
            "repo": meta["repo"],
            "sha": meta["sha"],
            "commit_date": meta["commit_date"],
            "stats": meta["stats"],
            "findings": len(findings),
            "high": sum(f["severity"] == "high" for f in findings),
            "top": [_brief(f) for f in _top_per_kind(findings)],
            "headline": [_brief(f) for f in findings if f["headline"]],
            "modules": [
                {"id": m["id"], "lang": m["lang"], "loc": m["loc"], "hotspot": m["hotspot"]}
                for m in sorted(graph_json["modules"], key=lambda m: (-m["loc"], m["id"]))[:INDEX_MODULES]
            ],
            "drift": _drift_tally(folder),
            "summary": (read_json(folder / "summary.json") if (folder / "summary.json").exists() else {}).get("text"),
            "signals": {**_signals(findings, history),
                        "duplication_share": dup["share"] if dup else None,
                        "duplicated_lines": dup["duplicated_lines"] if dup else None,
                        "core_doc_coverage": doc["core"]["method_share"] if doc else None,
                        "core_classes": doc["core"]["classes"] if doc else None,
                        "endpoint_security": graph_security,
                        "layer_violations": sum(f["type"] == "layer-violation" for f in findings)},
            "llm_usage": usage.get("total"),
        })
    write_json(out_root / "index.json", repos)
    return len(repos)
