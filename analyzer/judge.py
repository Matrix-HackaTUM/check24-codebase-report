import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from tree_sitter import Node

from analyzer import generic
from analyzer.common import CODE_FILE, load_meta, read_json, write_json
from analyzer.llm import Client, LLMError, save_usage
from analyzer.parsers import parser_for

MAX_EXCERPT_LINES = 60
PARALLEL_CALLS = 10
HEADER_LINES = 15
METHOD_NODES = {"method_declaration", "constructor_declaration", "method_definition"}
DRY_RUN_DIR = Path("cache/judge-prompts")
JUDGED_SEVERITIES = ("high", "medium")

SYSTEM = (
    "You are a senior software architect reviewing one finding from a static analysis of the repository {repo}. "
    "The facts were measured by tools and are correct; never invent numbers, classes or files. "
    "Using the facts and the numbered code excerpt, write a judgment of 2-3 sentences that says "
    "(1) which design problem the evidence points to, (2) why it matters when changing this code, and "
    "(3) the first concrete step to improve it. Cite code as path:start-end, using only line numbers shown "
    "in the excerpt, at most 3 citations. If the excerpt does not support a claim, say what is uncertain instead of guessing. "
    'Reply with JSON only: {{"assessment": "...", "citations": [{{"file": "...", "start_line": 1, '
    '"end_line": 2}}], "confidence": "high|medium|low"}}'
)


TYPE_HINTS = {
    "endpoint-auth": "For this finding, judge from the code whether these endpoints rely on another mechanism "
                     "(a token or secret in the request, a check inside a called method, a public-by-design purpose) "
                     "or look unprotected, and say which; the first step is what a reviewer should verify or add.",
}


def run(out: Path, dry_run: bool = False) -> dict:
    meta = load_meta(out)
    root = Path(meta["checkout"])
    findings = read_json(out / "findings.json")
    graph = {n["id"]: n for n in read_json(out / "graph.json")["nodes"]}
    client = Client(dry_run=dry_run)
    known = repo_symbols(out)

    jobs, prompts = [], []
    for f in findings:
        if f["severity"] not in JUDGED_SEVERITIES:
            f["llm_assessment"] = None
            continue
        excerpt, shown = _excerpt(root, f, graph)
        messages = [
            {"role": "system", "content": SYSTEM.format(repo=meta["repo"])},
            {"role": "user", "content": _user_prompt(f, excerpt)},
        ]
        prompts.append({"id": f["id"], "messages": messages})
        jobs.append((f, shown, messages))

    def ask(messages: list[dict]) -> str | LLMError | None:
        try:
            return client.complete(messages)
        except LLMError as e:
            return e

    with ThreadPoolExecutor(max_workers=PARALLEL_CALLS) as pool:
        answers = list(pool.map(ask, [messages for _, _, messages in jobs]))

    judged, failed = 0, []
    for (f, shown, messages), answer in zip(jobs, answers):
        if isinstance(answer, LLMError):
            failed.append(f"{f['id']}: {answer}")
        elif answer is not None:
            source = "\n".join(m["content"] for m in messages)
            f.update(_verdict(answer, shown, client.model, source, known))
            judged += 1

    write_json(out / "findings.json", findings)
    if not dry_run:
        save_usage(out, "judge", client)
    if dry_run:
        write_json(DRY_RUN_DIR / f"{out.name}.json", prompts)
    chars = sum(len(m["content"]) for p in prompts for m in p["messages"])
    return {
        "model": client.model,
        "findings_asked": len(prompts),
        "judged": judged,
        "usage": client.usage.as_dict(),
        "analysis_tokens": client.usage.analysis_totals(),
        "prompt_size": f"~{chars // 4:,} tokens for {len(prompts)} prompts",
        "dry_run": f"prompts written to {DRY_RUN_DIR / (out.name + '.json')}" if dry_run else "no",
        "failed": failed[:3],
    }


def _user_prompt(f: dict, excerpt: str) -> str:
    metrics = {k: v for k, v in f["evidence"]["metrics"].items() if not isinstance(v, (list, dict))}
    facts = "\n".join(f"- {x}" for x in f["evidence"]["facts"])
    return (
        f"Finding: {f['title']}\nType: {f['type']} ({f['level']} level), severity {f['severity']}\n\n"
        f"Facts:\n{facts}\n\nMetrics: {json.dumps(metrics, sort_keys=True)}\n\n"
        + (TYPE_HINTS.get(f["type"], "") and f"{TYPE_HINTS[f['type']]}\n\n") +
        f"Code excerpt (path:line | code):\n{excerpt}"
    )


def _excerpt(root: Path, f: dict, graph: dict) -> tuple[str, set[tuple[str, int]]]:
    lines: list[tuple[str, int]] = []
    if f["type"] in ("god-class", "hotspot"):
        node = graph[f["nodes"][0]]
        lines = _class_outline(root, node)
    elif f["type"] in ("duplication", "endpoint-auth"):
        for loc in f["locations"][:2]:
            end = min(loc["end_line"], loc["start_line"] + MAX_EXCERPT_LINES // 2 - 1)
            lines += [(loc["file"], n) for n in range(loc["start_line"], end + 1)]
    else:
        for loc in f["locations"]:
            lines.append((loc["file"], loc["start_line"]))
            usage = _first_usage(root, loc["file"], loc["start_line"])
            if usage:
                lines.append((loc["file"], usage))
        if f["type"] == "class-cycle":
            for member in f["evidence"]["metrics"]["cycle"]:
                lines.append((member, graph[member]["start_line"]))
    lines = sorted(set(lines))[:MAX_EXCERPT_LINES]

    cache: dict[str, list[str]] = {}
    rendered = []
    for file, number in lines:
        text = cache.setdefault(file, _read_lines(root / file))
        code = text[number - 1].rstrip() if 0 < number <= len(text) else ""
        rendered.append(f"{file}:{number} | {code[:200]}")
    return "\n".join(rendered), set(lines)


def _class_outline(root: Path, node: dict) -> list[tuple[str, int]]:
    file, start, end = node["id"], node["start_line"], node["end_line"]
    src = (root / file).read_bytes()
    text = src.decode("utf-8", errors="replace").splitlines()
    header = [
        (file, n) for n in range(start, min(end, start + HEADER_LINES * 3) + 1)
        if n <= len(text) and text[n - 1].strip() and not text[n - 1].lstrip().startswith(("*", "/*", "//"))
    ][:HEADER_LINES]
    tree, kinds = _outline_parser(node["lang"], file, src)
    methods = sorted({
        _signature_line(n) for n in _walk(tree.root_node)
        if n.type in kinds and start <= _signature_line(n) <= end
    }) if tree else []
    room = MAX_EXCERPT_LINES - len(header)
    picked = [m for m in methods if not header or m > header[-1][1]]
    if len(picked) > room:
        step = len(picked) / room
        picked = [picked[int(i * step)] for i in range(room)]
    return header + [(file, m) for m in picked]


def _outline_parser(lang: str, file: str, src: bytes):
    if lang == "java":
        return parser_for("java").parse(src), METHOD_NODES
    if lang == "ts":
        return parser_for("tsx" if file.endswith(".tsx") else "ts").parse(src), METHOD_NODES
    if generic.precision(lang) == "names":
        return generic.syntax_tree(src, lang), generic.FUNCTION_TYPES
    return None, set()


def _signature_line(node: Node) -> int:
    name = node.child_by_field_name("name")
    return (name or node).start_point[0] + 1


def _walk(node: Node):
    stack = [node]
    while stack:
        n = stack.pop()
        yield n
        stack.extend(n.children)


def _first_usage(root: Path, file: str, import_line: int) -> int | None:
    text = _read_lines(root / file)
    if not (0 < import_line <= len(text)):
        return None
    names = re.findall(r"\b([A-Z]\w+)\b", text[import_line - 1].split(" from ")[0])
    if not names:
        return None
    name = names[-1]
    pattern = re.compile(rf"\b{re.escape(name)}\b")
    for i in range(import_line, len(text)):
        line = text[i]
        if pattern.search(line) and not line.lstrip().startswith(("import ", "package ", "*", "//", "/*")):
            return i + 1
    return None


def _read_lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


NUMBER = re.compile(r"(?<![\w.])(\d[\d,]*(?:\.\d+)?)(?![\w])")
CODE_REFERENCE = re.compile(
    CODE_FILE + r":\d+(?:\s*[-–]\s*\d+)?(?:\s*,\s*\d+(?:\s*[-–]\s*\d+)?)*"
    r"|\blines?\s+\d+(?:\s*[-–]\s*\d+)?"
)


CAMEL = re.compile(r"\b(?:[A-Z][a-z0-9]+(?:[A-Z][A-Za-z0-9]*)+|[A-Z]{2,}[a-z][A-Za-z0-9]*)\b")
BACKTICKED = re.compile(r"`([^`]+)`")
IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")
PLURAL_ACRONYM = re.compile(r"[A-Z]{2,}s")
GENERIC_WORDS = {
    "JavaScript", "TypeScript", "GitHub", "OAuth", "OpenID", "WebSocket", "PostgreSQL", "MySQL", "LiveKit",
    "DevOps", "JavaDoc", "Javadoc", "NgModule", "RxJS", "OpenAPI", "IntelliJ", "LaTeX", "PlantUML",
}


def symbols_in(text: str) -> set[str]:
    text = CODE_REFERENCE.sub(" ", text)
    found = set(CAMEL.findall(text))
    for chunk in BACKTICKED.findall(text):
        found.update(IDENTIFIER.findall(chunk))
    return {s for s in found if s not in GENERIC_WORDS and not PLURAL_ACRONYM.fullmatch(s)}


def unverified_symbols(text: str, source: str, known: set[str]) -> list[str]:
    in_source = set(IDENTIFIER.findall(source))
    names = "\n".join(sorted(known)).lower()
    return sorted(s for s in symbols_in(text)
                  if s not in in_source and s not in known and s.lower() not in names)


def repo_symbols(out: Path) -> set[str]:
    path = out / "parse.json"
    if not path.is_file():
        return set()
    names = set()
    for f in read_json(path)["files"]:
        names.add(f["file"].rsplit("/", 1)[-1].split(".")[0])
        for t in f["types"]:
            names.update(t["name"].split("."))
    return names


def _numbers(text: str) -> set[str]:
    found = set()
    for m in NUMBER.finditer(text):
        token = m.group(1).replace(",", "").rstrip(".")
        if token:
            found.add(token.rstrip("0").rstrip(".") if "." in token else token)
    return found


def checked_numbers(assessment: str) -> set[str]:
    return _numbers(CODE_REFERENCE.sub(" ", assessment))


def unverified_numbers(assessment: str, source: str) -> list[str]:
    known = _numbers(source)
    missing = checked_numbers(assessment) - known
    if not missing:
        return []
    lines = [sorted({float(n) for n in _numbers(line) if float(n) > 0}) for line in source.splitlines()]
    lines = [values for values in lines if len(values) > 1]
    return sorted((m for m in missing if not any(_derivable(m, values) for values in lines)),
                  key=lambda x: (len(x), x))


def _derivable(written: str, values: list[float]) -> bool:
    target = float(written)
    decimals = len(written.split(".", 1)[1]) if "." in written else 0
    for i, a in enumerate(values):
        for b in values[i + 1:]:
            candidates = (b - a, b / a, (b - a) / a * 100, a / b * 100)
            if any(round(c, decimals) == target for c in candidates):
                return True
    return False


def _verdict(content: str, shown: set[tuple[str, int]], model: str, source: str, known: set[str]) -> dict:
    data = _parse_json(content)
    if data is None:
        text = content.strip()[:1000]
        return {"llm_assessment": text, "llm_citations": [], "llm_confidence": None,
                "llm_model": model, "llm_dropped_citations": 0,
                "llm_unverified_numbers": unverified_numbers(text, source),
                "llm_numbers_checked": len(checked_numbers(text)),
                "llm_unverified_symbols": unverified_symbols(text, source, known),
                "llm_symbols_checked": len(symbols_in(text))}
    valid, dropped = [], 0
    shown_files = {f for f, _ in shown}
    for c in data.get("citations") or []:
        file = _match_file(str(c.get("file", "")), shown_files)
        try:
            start, end = int(c.get("start_line")), int(c.get("end_line", c.get("start_line")))
        except (TypeError, ValueError):
            dropped += 1
            continue
        if file and any((file, n) in shown for n in range(start, end + 1)):
            valid.append({"file": file, "start_line": start, "end_line": end})
        else:
            dropped += 1
    assessment = str(data.get("assessment", "")).strip()
    return {
        "llm_assessment": assessment,
        "llm_citations": valid,
        "llm_confidence": data.get("confidence"),
        "llm_model": model,
        "llm_dropped_citations": dropped,
        "llm_unverified_numbers": unverified_numbers(assessment, source),
        "llm_numbers_checked": len(checked_numbers(assessment)),
        "llm_unverified_symbols": unverified_symbols(assessment, source, known),
        "llm_symbols_checked": len(symbols_in(assessment)),
    }


def _parse_json(content: str) -> dict | None:
    text = content.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        return None
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None


def _match_file(cited: str, files: set[str]) -> str | None:
    cited = cited.split(":")[0].strip()
    if cited in files:
        return cited
    matches = sorted(f for f in files if cited and f.endswith("/" + cited.lstrip("/")))
    return matches[0] if len(matches) == 1 else None
