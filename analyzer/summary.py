from pathlib import Path

from analyzer.common import load_meta, read_json, write_json
from analyzer.judge import _parse_json, checked_numbers, repo_symbols, symbols_in, unverified_numbers, unverified_symbols
from analyzer.llm import Client, save_usage

FACTS_PER_FINDING = 2
DRIFT_ITEMS = 3

SYSTEM = (
    "You are a senior software architect summarising a static analysis of the repository {repo} for an engineering "
    "lead who has never seen the code. The facts were measured by tools and are correct; never invent numbers, "
    "classes, modules or files, and use only numbers that appear in the facts. Write 3-4 sentences of plain prose: "
    "(1) what the codebase is and how large, (2) its main structural risk and why it matters when changing code, "
    "(3) where to start, naming the first finding by its rank as #1, (4) whether it got better or worse since the "
    "cutoff date, if those facts are given, worded as signals rather than proof. No lists, no markdown. "
    'Reply with JSON only: {{"summary": "..."}}'
)


def run(out: Path, dry_run: bool = False) -> dict:
    meta = load_meta(out)
    facts = _facts(out, meta)
    client = Client(dry_run=dry_run)
    messages = [
        {"role": "system", "content": SYSTEM.format(repo=meta["repo"])},
        {"role": "user", "content": facts},
    ]
    answer = client.complete(messages)
    if answer is None:
        return {"dry_run": facts}
    data = _parse_json(answer) or {"summary": answer.strip()}
    text = str(data.get("summary", "")).strip()
    known = repo_symbols(out)
    result = {
        "text": text,
        "model": client.model,
        "numbers_checked": len(checked_numbers(text)),
        "unverified_numbers": unverified_numbers(text, facts),
        "symbols_checked": len(symbols_in(text)),
        "unverified_symbols": unverified_symbols(text, facts, known),
    }
    write_json(out / "summary.json", result)
    save_usage(out, "summary", client)
    return {"summary": text, "unverified_numbers": result["unverified_numbers"],
            "unverified_symbols": result["unverified_symbols"]}


def _facts(out: Path, meta: dict) -> str:
    stats = meta["stats"]
    graph = read_json(out / "graph.json")
    findings = read_json(out / "findings.json")
    lines = [
        f"Repository: {meta['repo']} at commit {meta['sha'][:10]} from {meta['commit_date'][:10]}",
        f"Size: {stats['loc']:,} lines of code in {stats['files']:,} files, {stats['modules']} modules, "
        f"{stats['edges']:,} dependencies",
        "Languages: " + ", ".join(f"{l['name']} {l['loc']:,} lines" for l in graph.get("languages", [])),
        f"Findings: {len(findings)} in total, {sum(f['severity'] == 'high' for f in findings)} high severity",
        "",
        "Headline findings, in ranked order:",
    ]
    for f in findings:
        if not f["headline"]:
            continue
        lines.append(f"#{f['rank']} [{f['severity']}, {f['type']}] {f['title']}")
        lines += [f"   - {fact}" for fact in f["evidence"]["facts"][:FACTS_PER_FINDING]]
    lines.append("")
    lines += _signals(out, graph)
    return "\n".join(lines)


def _signals(out: Path, graph: dict) -> list[str]:
    lines = ["Other measurements:"]
    if (out / "duplication.json").exists():
        dup = read_json(out / "duplication.json")
        lines.append(f"- duplicated code: {dup['share']:.1%} of normalized lines")
    doc = graph.get("documentation")
    if doc:
        lines.append(f"- documented public methods in the most-used classes: {doc['core']['method_share']:.0%}")
    sec = graph.get("security")
    if sec and sec["endpoints"]:
        if sec["convention"] == "annotations":
            lines.append(f"- {sec['annotated']:,} of {sec['endpoints']:,} web endpoints declare authorization with "
                         f"annotations; {sec['undeclared']} declare none")
        else:
            lines.append(f"- {sec['endpoints']:,} web endpoints; authorization is checked in code, not declared")
    if (out / "drift.json").exists():
        drift = read_json(out / "drift.json")
        items = drift["architecture"] + drift["hotspots"] + drift["signals"]
        worse = [i for i in items if i["verdict"] == "degradation"]
        better = [i for i in items if i["verdict"] == "improvement"]
        lines.append(f"- since {drift['cutoff']}: {len(better)} changes judged improvements, {len(worse)} "
                     f"degradations, {len(items) - len(better) - len(worse)} neutral")
        lines += [f"   - worse: {i['title']}" for i in worse[:DRIFT_ITEMS]]
        lines += [f"   - better: {i['title']}" for i in better[:DRIFT_ITEMS]]
    return lines
