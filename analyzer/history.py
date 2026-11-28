import hashlib
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from itertools import combinations
from pathlib import Path

from analyzer.common import git, load_meta, read_json, write_json
from analyzer.filters import exclusion_reason

AI_ERA_CUTOFF = "2025-03-01"
BUG_FIX = re.compile(
    r"\b(?:fix|fixes|fixed|fixing|bug|bugs|bugfix|hotfix|regression)\b|\b(?:fixes|closes|resolves)\s+#\d+",
    re.IGNORECASE,
)
RECENT_DAYS = 365
MAX_COCHANGE_FILES = 30
BULK_COMMIT_FILES = 100
HISTORY_JOBS = 6
HISTORY_VERSION = "4"
HISTORY_CACHE = Path("cache/history")
MIN_COCHANGE = 5
LARGE_COMMIT_LINES = 1000

CODE_EXTENSIONS = (".java", ".kt", ".ts", ".tsx", ".js", ".mjs", ".cjs", ".html", ".css", ".scss", ".py", ".go", ".rs", ".swift")

AI_TOOL = re.compile(
    r"\b(claude|copilot|cursor|codex|devin|gemini|chatgpt|openai|aider|windsurf|codeium|jules|junie|coderabbit|sweep)(?:ai)?\b", re.I
)
CO_AUTHOR = re.compile(r"^co-authored-by:(.*)$", re.I | re.M)
GENERATED_WITH = re.compile(r"generated (?:with|by) \[?(claude code|copilot|cursor|codex|aider|gemini|windsurf)", re.I)
AI_AUTHOR = re.compile(
    r"(copilot-swe-agent|copilot\[bot\]|devin-ai-integration|claude\[bot\]|cursor\[bot\]|cursoragent|codex\[bot\]|google-labs-jules|coderabbitai)",
    re.I,
)
AI_INSTRUCTION_FILE = re.compile(
    r"(^|/)(CLAUDE\.md|AGENTS\.md|GEMINI\.md|\.cursorrules|\.windsurfrules|copilot-instructions\.md|SKILL\.md"
    r"|[^/]+\.instructions\.md|[^/]+\.prompt\.md)$|(^|/)\.(cursor|claude|junie|windsurf)/"
)


@dataclass
class FileStats:
    commits: int = 0
    lines: int = 0
    recent_commits: int = 0
    recent_lines: int = 0
    recent_fix_commits: int = 0
    after_cutoff_commits: int = 0
    after_cutoff_lines: int = 0
    ai_commits: int = 0
    ai_lines: int = 0
    first: str = ""
    last: str = ""
    bulk_commits: int = 0
    authors: Counter = field(default_factory=Counter)


@dataclass
class MonthStats:
    commits: int = 0
    code_added: int = 0
    code_deleted: int = 0
    test_added: int = 0
    test_deleted: int = 0
    ai_commits: int = 0
    ai_code_lines: int = 0
    large_commits: int = 0
    fix_commits: int = 0
    bulk_commits: int = 0
    authors: set = field(default_factory=set)
    sizes: list = field(default_factory=list)


def run(out: Path) -> dict:
    meta = load_meta(out)
    root = Path(meta["checkout"])
    tracked = {f["file"] for f in read_json(out / "inventory.json")["files"]}
    units = _component_units(out)
    cache = _cache_path(meta["sha"], tracked, units)
    if cache.is_file():
        cached = read_json(cache)
        write_json(out / "history.json", cached["history"], compact=True)
        return {**cached["summary"], "cache": "hit"}
    history, summary = _analyze(root, meta["sha"], tracked, units)
    write_json(out / "history.json", history, compact=True)
    write_json(cache, {"history": history, "summary": summary}, compact=True)
    return {**summary, "cache": "miss"}


def _component_units(out: Path) -> dict[str, list[str]]:
    parse_path = out / "parse.json"
    if not parse_path.is_file():
        return {}
    return {f["file"]: f["companions"] for f in read_json(parse_path)["files"] if f.get("companions")}


def _cache_path(sha: str, tracked: set[str], units: dict[str, list[str]]) -> Path:
    unit_lines = [f"{owner}={','.join(parts)}" for owner, parts in sorted(units.items())]
    key = hashlib.sha256("\n".join([HISTORY_VERSION, sha, *sorted(tracked), *unit_lines]).encode()).hexdigest()
    return HISTORY_CACHE / f"{key}.json"


def _analyze(root: Path, sha: str, tracked: set[str], units: dict[str, list[str]]) -> tuple[dict, dict]:
    part_of = {owner: owner for owner in units}
    for owner, parts in units.items():
        for part in parts:
            part_of.setdefault(part, owner)
    unit_stats: dict[str, dict] = {
        owner: {"commits": 0, "recent_commits": 0, "recent_lines": 0, "recent_fix_commits": 0} for owner in units
    }
    head_ts = int(git(root, "show", "-s", "--format=%at", sha))
    recent_since = head_ts - RECENT_DAYS * 86400
    cutoff_ts = int(datetime.fromisoformat(AI_ERA_CUTOFF).replace(tzinfo=timezone.utc).timestamp())

    files: dict[str, FileStats] = defaultdict(FileStats)
    months: dict[str, MonthStats] = defaultdict(MonthStats)
    pairs: Counter = Counter()
    alias: dict[str, str] = {}
    seen: set[str] = set()
    instruction_files: dict[str, dict] = {}
    ai_commits = []
    bulk_commits = []
    tools = Counter()
    total = 0

    for commit in _commits(root, sha):
        total += 1
        date = _date(commit.ts)
        commit_tools = _ai_tools(commit)
        is_fix = bool(BUG_FIX.search(commit.body.strip().split("\n", 1)[0]))
        month = months[date[:7]]
        month.commits += 1
        if is_fix:
            month.fix_commits += 1
        month.authors.add(commit.author)
        if commit_tools:
            month.ai_commits += 1
            tools.update(commit_tools)

        bulk = len(commit.changes) > BULK_COMMIT_FILES
        if bulk:
            month.bulk_commits += 1
            bulk_commits.append({
                "sha": commit.sha, "date": date, "files": len(commit.changes),
                "subject": commit.body.strip().split("\n", 1)[0][:120],
            })
        touched = []
        unit_lines: dict[str, int] = {}
        code_lines = 0
        _implicit_moves(commit.changes, tracked, seen, alias)
        for path, old, lines, added, deleted in commit.changes:
            current = alias.get(path, path)
            seen.add(path)
            if old:
                alias[old] = current
            if AI_INSTRUCTION_FILE.search(path):
                instruction_files[path] = {"path": path, "first_commit": commit.sha, "first_date": date}
            kind = _kind(path)
            if kind == "code":
                month.code_added += added
                month.code_deleted += deleted
                code_lines += lines
            elif kind == "test":
                month.test_added += added
                month.test_deleted += deleted
            if current in tracked:
                touched.append(current)
                if not bulk and current in part_of:
                    unit_lines[part_of[current]] = unit_lines.get(part_of[current], 0) + lines
                _record(files[current], commit, date, lines, commit_tools, recent_since, cutoff_ts, bulk, is_fix)

        if code_lines:
            month.sizes.append(code_lines)
            if code_lines >= LARGE_COMMIT_LINES:
                month.large_commits += 1
        if commit_tools:
            month.ai_code_lines += code_lines
            ai_commits.append({"sha": commit.sha, "date": date, "tools": sorted(commit_tools), "code_lines": code_lines})
        for owner, changed in unit_lines.items():
            stats = unit_stats[owner]
            stats["commits"] += 1
            if commit.ts >= recent_since:
                stats["recent_commits"] += 1
                stats["recent_lines"] += changed
                if is_fix:
                    stats["recent_fix_commits"] += 1
        unique = sorted(set(touched))
        if 2 <= len(unique) <= MAX_COCHANGE_FILES:
            pairs.update(combinations(unique, 2))

    file_out = {path: _file_json(s) for path, s in files.items()}
    for owner, stats in unit_stats.items():
        if owner in file_out:
            file_out[owner]["component"] = stats
    cochange = [
        {"a": a, "b": b, "count": n, "confidence": round(n / min(files[a].commits, files[b].commits), 3)}
        for (a, b), n in pairs.items()
        if n >= MIN_COCHANGE
    ]
    cochange.sort(key=lambda p: (-p["count"], p["a"], p["b"]))
    monthly = [_month_json(m, s) for m, s in sorted(months.items())]
    ai_commits.sort(key=lambda c: (c["date"], c["sha"]))
    bulk_commits.sort(key=lambda c: (c["date"], c["sha"]))

    history = {
        "window": {"until": _date(head_ts), "recent_since": _date(recent_since), "ai_era_cutoff": AI_ERA_CUTOFF},
        "commits": total,
        "files": file_out,
        "cochange": cochange,
        "bulk_commits": bulk_commits,
        "renamed_from": {old: current for old, current in sorted(alias.items()) if current in tracked and old != current},
        "monthly": monthly,
        "ai": {
            "attributed_commits": ai_commits,
            "by_tool": dict(sorted(tools.items())),
            "instruction_files": sorted(instruction_files.values(), key=lambda f: (f["first_date"], f["path"])),
        },
    }
    summary = _summary(total, file_out, cochange, monthly, ai_commits, tools, instruction_files)
    summary["bulk_commits"] = f"{len(bulk_commits)} commits touching > {BULK_COMMIT_FILES} files left out of file churn"
    return history, summary


@dataclass
class Commit:
    sha: str
    ts: int
    author: str
    body: str
    ai_author: str
    changes: list


def _commits(root: Path, sha: str):
    shas = git(root, "rev-list", "--no-merges", sha).split()
    if not shas:
        return
    size = -(-len(shas) // HISTORY_JOBS)
    chunks = [shas[i:i + size] for i in range(0, len(shas), size)]
    with ThreadPoolExecutor(max_workers=len(chunks)) as pool:
        for commits in pool.map(partial(_log_chunk, root), chunks):
            yield from commits


def _log_chunk(root: Path, shas: list[str]) -> list[Commit]:
    cmd = [
        "git", "-C", str(root), "log", "--no-walk=unsorted", "--stdin", "-M", "--numstat", "-z",
        "--format=%x1e%H%x1f%at%x1f%aN%x1f%aE%x1f%B%x1f",
    ]
    result = subprocess.run(cmd, input="\n".join(shas).encode(), capture_output=True, check=True)
    records = result.stdout.split(b"\x1e")
    return [_parse_commit(r.decode("utf-8", errors="replace")) for r in records if r]


def _parse_commit(record: str) -> Commit:
    sha, ts, name, email, body, rest = record.split("\x1f", 5)
    tokens = rest.lstrip("\0\n").split("\0")
    changes = []
    i = 0
    while i < len(tokens):
        token = tokens[i].lstrip("\n")
        i += 1
        if not token:
            continue
        added, deleted, path = token.split("\t", 2)
        old = None
        if not path:
            old, path = tokens[i], tokens[i + 1]
            i += 2
        a = int(added) if added.isdigit() else 0
        d = int(deleted) if deleted.isdigit() else 0
        changes.append((path, old, a + d, a, d))
    author = email.lower() or name.lower()
    match = AI_AUTHOR.search(f"{name} {email}")
    return Commit(sha, int(ts), author, body, match.group(1).lower() if match else "", changes)


def _implicit_moves(changes: list, tracked: set[str], seen: set[str], alias: dict[str, str]) -> None:
    by_name: dict[str, list[str]] = defaultdict(list)
    for path, old, *_ in changes:
        if old is None:
            by_name[path.rsplit("/", 1)[-1]].append(path)
    for paths in by_name.values():
        if len(paths) != 2:
            continue
        known = [p for p in paths if p in tracked or p in seen or p in alias]
        if len(known) == 1:
            unknown = paths[1] if known[0] == paths[0] else paths[0]
            alias[unknown] = alias.get(known[0], known[0])


def _ai_tools(commit: Commit) -> set[str]:
    found = set()
    for line in CO_AUTHOR.findall(commit.body):
        found.update(t.lower() for t in AI_TOOL.findall(line))
    found.update(m.split()[0].lower() for m in GENERATED_WITH.findall(commit.body))
    if commit.ai_author:
        found.update({t.lower() for t in AI_TOOL.findall(commit.ai_author)} or {"ai-bot"})
    return found


def _kind(path: str) -> str | None:
    if not path.endswith(CODE_EXTENSIONS):
        return None
    reason = exclusion_reason(path, "")
    if reason is None:
        return "code"
    return "test" if reason == "test" else None


def _record(s: FileStats, commit: Commit, date: str, lines: int, tools: set, recent_since: int, cutoff_ts: int,
            bulk: bool, is_fix: bool) -> None:
    s.first = date
    if not s.last:
        s.last = date
    if bulk:
        s.bulk_commits += 1
        return
    s.commits += 1
    s.lines += lines
    s.authors[commit.author] += 1
    if commit.ts >= recent_since:
        s.recent_commits += 1
        s.recent_lines += lines
        if is_fix:
            s.recent_fix_commits += 1
    if commit.ts >= cutoff_ts:
        s.after_cutoff_commits += 1
        s.after_cutoff_lines += lines
    if tools:
        s.ai_commits += 1
        s.ai_lines += lines


def _file_json(s: FileStats) -> dict:
    return {
        "commits": s.commits,
        "lines": s.lines,
        "recent_commits": s.recent_commits,
        "recent_lines": s.recent_lines,
        "recent_fix_commits": s.recent_fix_commits,
        "after_cutoff_commits": s.after_cutoff_commits,
        "after_cutoff_lines": s.after_cutoff_lines,
        "ai_commits": s.ai_commits,
        "ai_lines": s.ai_lines,
        "authors": len(s.authors),
        "top_author_share": round(max(s.authors.values()) / s.commits, 3) if s.commits else 0.0,
        "bulk_commits": s.bulk_commits,
        "first": s.first,
        "last": s.last,
    }


def _month_json(month: str, s: MonthStats) -> dict:
    sizes = sorted(s.sizes)
    return {
        "month": month,
        "commits": s.commits,
        "authors": len(s.authors),
        "code_added": s.code_added,
        "code_deleted": s.code_deleted,
        "test_added": s.test_added,
        "test_deleted": s.test_deleted,
        "ai_commits": s.ai_commits,
        "ai_code_lines": s.ai_code_lines,
        "large_commits": s.large_commits,
        "fix_commits": s.fix_commits,
        "bulk_commits": s.bulk_commits,
        "p50_commit_lines": _percentile(sizes, 0.5),
        "p90_commit_lines": _percentile(sizes, 0.9),
    }


def _percentile(sorted_values: list[int], q: float) -> int:
    if not sorted_values:
        return 0
    return sorted_values[min(len(sorted_values) - 1, int(q * len(sorted_values)))]


def _date(ts: int) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")


def _summary(total, files, cochange, monthly, ai_commits, tools, instruction_files) -> dict:
    before = [m for m in monthly if m["month"] < AI_ERA_CUTOFF[:7]][-24:]
    after = [m for m in monthly if m["month"] >= AI_ERA_CUTOFF[:7]]
    top = sorted(files.items(), key=lambda kv: (-kv[1]["recent_lines"], kv[0]))[:10]
    return {
        "commits": total,
        "files_with_history": len(files),
        "cochange_pairs": len(cochange),
        "ai_attributed_commits": f"{len(ai_commits)} {dict(sorted(tools.items()))}",
        "ai_instruction_files": f"{len(instruction_files)} (first {min((f['first_date'] for f in instruction_files.values()), default='-')})",
        "per_month_24m_before_vs_after": _compare(before, after),
        "top_recent_churn": [f"{v['recent_lines']:>6} lines {v['recent_commits']:>4}c  {k}" for k, v in top],
    }


def _compare(before: list[dict], after: list[dict]) -> str:
    def avg(rows, key):
        return round(sum(r[key] for r in rows) / len(rows)) if rows else 0

    def test_ratio(rows):
        code = sum(r["code_added"] for r in rows)
        return round(sum(r["test_added"] for r in rows) / code, 2) if code else 0

    return (
        f"commits {avg(before, 'commits')}→{avg(after, 'commits')}, "
        f"code+ {avg(before, 'code_added')}→{avg(after, 'code_added')}, "
        f"p90 commit {avg(before, 'p90_commit_lines')}→{avg(after, 'p90_commit_lines')} lines, "
        f"large commits {avg(before, 'large_commits')}→{avg(after, 'large_commits')}, "
        f"test/code added {test_ratio(before)}→{test_ratio(after)}"
    )
