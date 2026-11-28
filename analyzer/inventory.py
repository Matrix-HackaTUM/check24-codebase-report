import json
import subprocess
from collections import Counter
from pathlib import Path

from analyzer.common import git, load_meta, update_stats, write_json
from analyzer.filters import exclusion_reason, scc_exclude_dirs

GENERATOR_MARKERS = (".openapi-generator", ".openapi-generator-ignore")
BUNDLED_LINE = 20_000


def run(out: Path) -> dict:
    meta = load_meta(out)
    root = Path(meta["checkout"])
    tracked = set(git(root, "ls-files", "-z").split("\0"))
    generated_dirs = _generated_dirs(tracked)

    kept, excluded = [], Counter()
    for entry in _scc(root):
        path = entry["Location"].removeprefix("./")
        if path not in tracked:
            excluded["untracked"] += 1
            continue
        reason = exclusion_reason(path, entry["Language"])
        if reason is None and any(path.startswith(d) for d in generated_dirs):
            reason = "generated"
        if reason is None and _bundled(root / path):
            reason = "bundled"
        if reason:
            excluded[reason] += 1
            continue
        kept.append({
            "file": path,
            "language": entry["Language"],
            "lines": entry["Lines"],
            "code": entry["Code"],
            "comment": entry["Comment"],
            "blank": entry["Blank"],
            "complexity": entry["Complexity"],
        })
    kept.sort(key=lambda f: f["file"])

    by_language = Counter()
    for f in kept:
        by_language[f["language"]] += f["code"]
    loc = sum(f["code"] for f in kept)
    write_json(out / "inventory.json", {
        "files": kept,
        "by_language": dict(sorted(by_language.items())),
        "excluded": dict(sorted(excluded.items())),
    })
    update_stats(out, files=len(kept), loc=loc)
    return {
        "files": len(kept),
        "loc": loc,
        "top_languages": dict(by_language.most_common(6)),
        "excluded": dict(sorted(excluded.items())),
    }


def _bundled(path: Path) -> bool:
    try:
        with open(path, "rb") as f:
            return any(len(line) > BUNDLED_LINE for line in f)
    except OSError:
        return False


def _scc(root: Path) -> list[dict]:
    cmd = [
        "scc", "--by-file", "--format", "json", "--no-cocomo", "--no-min-gen",
        "--exclude-dir", ",".join([".git", *scc_exclude_dirs()]), ".",
    ]
    result = subprocess.run(cmd, cwd=root, check=True, capture_output=True, text=True)
    return [f for lang in json.loads(result.stdout) for f in lang["Files"]]


def _generated_dirs(tracked: set[str]) -> list[str]:
    dirs = set()
    for path in tracked:
        parts = path.split("/")
        for i, part in enumerate(parts[1:], start=1):
            if part in GENERATOR_MARKERS:
                dirs.add("/".join(parts[:i]) + "/")
                break
    return sorted(dirs)
