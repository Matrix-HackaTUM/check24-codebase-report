import json
import re
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from analyzer.common import git
from analyzer.judge import _parse_json, symbols_in, unverified_numbers, unverified_symbols
from analyzer.llm import Client, LLMError

GITHUB_CACHE = Path("cache/github")
PR_NUMBER = re.compile(r"(?:\(#|pull request #)(\d+)")
MAX_FILES = 6
MAX_PRS = 3
BODY_CHARS = 700
PARALLEL_CALLS = 8
VERDICTS = {"improvement", "degradation", "unclear"}

SYSTEM = (
    "You judge one change in the architecture of {repo} between {before} and {after}. You get measured facts "
    "about the change and the pull requests that changed the files involved, with their stated goals. Decide "
    "whether the change looks like a sensible step toward those goals (improvement), a warning sign (degradation), "
    "or cannot be judged from this evidence (unclear). Treat it as a signal, not proof. Never claim code was "
    "written by AI. Use only the facts and pull requests given and cite pull request numbers only from that list. "
    'Reply with JSON only: {{"verdict": "improvement|degradation|unclear", "reason": "<two sentences>", '
    '"prs": [<numbers>]}}'
)


def related_prs(root: Path, cutoff: str, files: list[str]) -> list[int]:
    if not files:
        return []
    counts: Counter = Counter()
    for extra in ([], ["--first-parent", "-m"]):
        subjects = git(root, "log", f"--since={cutoff}", "--format=%s", *extra, "--", *files[:MAX_FILES])
        counts.update(int(n) for n in PR_NUMBER.findall(subjects))
    return [n for n, _ in sorted(counts.items(), key=lambda kv: (-kv[1], -kv[0]))[:MAX_PRS]]


def pull_request(slug: str, number: int) -> dict | None:
    path = GITHUB_CACHE / slug.replace("/", "_") / f"{number}.json"
    if path.is_file():
        return json.loads(path.read_text())
    result = subprocess.run(
        ["gh", "api", f"repos/{slug}/pulls/{number}", "--jq", "{number, title, body, html_url, merged_at}"],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        return None
    data = json.loads(result.stdout)
    data["body"] = _clean(data.get("body") or "")[:BODY_CHARS]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, sort_keys=True))
    return data


def _clean(body: str) -> str:
    body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
    body = re.sub(r"- \[[ x]\][^\n]*", "", body)
    return re.sub(r"\n{2,}", "\n", body).strip()


def judge(items: list[dict], meta: dict, before_date: str, client: Client, known: set[str]) -> None:
    system = SYSTEM.format(repo=meta["repo"], before=before_date, after=meta["commit_date"][:10])

    def ask(item: dict):
        prs = "\n\n".join(
            f"PR #{p['number']}: {p['title']}\n{p['body']}" for p in item.get("prs", [])
        ) or "(no pull requests found for these files)"
        user = (f"Change: {item['title']}\nMeasured verdict by rule: {item['verdict']}\nFacts:\n"
                + "\n".join(f"- {f}" for f in item["facts"]) + f"\n\nPull requests:\n{prs}")
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        try:
            return client.complete(messages), user + system
        except LLMError as e:
            return e, ""

    with ThreadPoolExecutor(max_workers=PARALLEL_CALLS) as pool:
        answers = list(pool.map(ask, items))

    for item, (answer, source) in zip(items, answers):
        if isinstance(answer, LLMError) or not answer:
            continue
        data = _parse_json(answer) or {}
        allowed = {p["number"] for p in item.get("prs", [])}
        reason = str(data.get("reason", "")).strip()
        verdict = data.get("verdict") if data.get("verdict") in VERDICTS else "unclear"
        cited = [n for n in data.get("prs", []) if isinstance(n, int) and n in allowed]
        item["assessment"] = {
            "verdict": verdict,
            "reason": reason,
            "prs": sorted(cited),
            "model": client.model,
            "unverified_numbers": unverified_numbers(reason, source),
            "unverified_symbols": unverified_symbols(reason, source, known),
            "symbols_checked": len(symbols_in(reason)),
        }
