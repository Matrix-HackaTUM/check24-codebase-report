from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from analyzer.common import load_meta, read_json, write_json
from analyzer.judge import _parse_json
from analyzer.llm import Client, LLMError, save_usage

BATCH = 10
PARALLEL_CALLS = 10
TOP_CLASSES = 12
MAX_WORDS = 30
GROUPED = "(other)"

SYSTEM = (
    "You describe software modules of the repository {repo} for a developer who is new to it. "
    "For each module you get its class names, their roles (web, service, repository, domain, dto, component, ...) "
    "and which modules it depends on and is used by. Write one plain sentence of at most 20 words saying what the "
    "module is responsible for. Use only what the names and roles show; do not invent features, numbers or "
    "technologies. If the names do not reveal the purpose, say so briefly. "
    'Reply with JSON only: {{"descriptions": [{{"module": "<id>", "description": "<sentence>"}}]}}'
)


def run(out: Path, dry_run: bool = False) -> dict:
    meta = load_meta(out)
    graph = read_json(out / "graph.json")
    modules = sorted(graph["modules"], key=lambda m: m["id"])
    facts = _module_facts(graph)

    asked = [m["id"] for m in modules if not m["id"].endswith(GROUPED)]
    batches = [asked[i:i + BATCH] for i in range(0, len(asked), BATCH)]
    client = Client(dry_run=dry_run)
    system = SYSTEM.format(repo=meta["repo"])

    def ask(batch: list[str]) -> dict[str, str] | LLMError:
        user = "\n\n".join(facts[m] for m in batch)
        try:
            answer = client.complete([{"role": "system", "content": system}, {"role": "user", "content": user}])
        except LLMError as e:
            return e
        return _descriptions(answer, set(batch)) if answer else {}

    with ThreadPoolExecutor(max_workers=PARALLEL_CALLS) as pool:
        results = list(pool.map(ask, batches))

    described, failed = {}, []
    for batch, result in zip(batches, results):
        if isinstance(result, LLMError):
            failed.append(f"{batch[0]}..: {result}")
        else:
            described.update(result)
    for m in modules:
        if m["id"].endswith(GROUPED):
            m["description"] = "Smaller folders grouped together because their parent folder has too many to show."
        else:
            m["description"] = described.get(m["id"])
    graph["modules"] = modules
    write_json(out / "graph.json", graph, compact=True)
    if not dry_run:
        save_usage(out, "describe", client)
    return {
        "modules": len(modules),
        "described": sum(1 for m in modules if m["description"]),
        "calls": len(batches),
        "usage": client.usage.as_dict(),
        "analysis_tokens": client.usage.analysis_totals(),
        "failed": failed[:3],
    }


def _module_facts(graph: dict) -> dict[str, str]:
    members = defaultdict(list)
    for n in graph["nodes"]:
        members[n["module"]].append(n)
    outgoing, incoming = defaultdict(Counter), defaultdict(Counter)
    for e in graph["module_edges"]:
        outgoing[e["source"]][e["target"]] += e["weight"]
        incoming[e["target"]][e["source"]] += e["weight"]

    facts = {}
    for m in graph["modules"]:
        nodes = members[m["id"]]
        top = sorted(nodes, key=lambda n: (-n["fan_in"], -n["loc"], n["id"]))[:TOP_CLASSES]
        roles = Counter(n.get("role", "other") for n in nodes)
        lines = [
            f"Module: {m['id']} ({m['files']} files, {m['lang']})",
            "Main classes: " + ", ".join(f"{n['label']} ({n.get('role', 'other')})" for n in top),
            "Roles: " + ", ".join(f"{r} {c}" for r, c in roles.most_common(5)),
        ]
        if outgoing[m["id"]]:
            lines.append("Depends on: " + ", ".join(t for t, _ in _top(outgoing[m["id"]])))
        if incoming[m["id"]]:
            lines.append("Used by: " + ", ".join(t for t, _ in _top(incoming[m["id"]])))
        facts[m["id"]] = "\n".join(lines)
    return facts


def _top(counter: Counter, n: int = 4) -> list[tuple[str, int]]:
    return sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))[:n]


def _descriptions(answer: str, asked: set[str]) -> dict[str, str]:
    data = _parse_json(answer) or {}
    found = {}
    for item in data.get("descriptions", []) if isinstance(data, dict) else []:
        module, text = item.get("module"), str(item.get("description", "")).strip()
        if module in asked and text and len(text.split()) <= MAX_WORDS:
            found[module] = text
    return found
