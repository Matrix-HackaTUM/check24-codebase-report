import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from analyzer.common import git, write_json

REPOS_DIR = Path("repos")


def run(repo_arg: str, out: Path, rev: str) -> dict:
    name = out.name
    repo = _ensure_repo(repo_arg, name)
    sha = git(repo, "rev-parse", f"{rev}^{{commit}}").strip()
    checkout = _checkout_for(repo, sha, name)
    url = _web_url(repo)

    meta = {
        "repo": _slug(url) or name,
        "url": url,
        "sha": sha,
        "commit_date": git(repo, "show", "-s", "--format=%cI", sha).strip(),
        "analyzed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "permalink_base": f"{url}/blob/{sha}/" if url else None,
        "checkout": str(checkout),
        "stats": {},
    }
    write_json(out / "meta.json", meta)
    return {"repo": meta["repo"], "sha": sha, "commit_date": meta["commit_date"], "checkout": str(checkout)}


def _ensure_repo(repo_arg: str, name: str) -> Path:
    local = Path(repo_arg).expanduser()
    if local.is_dir():
        return local
    target = REPOS_DIR / name
    if not target.exists():
        REPOS_DIR.mkdir(exist_ok=True)
        subprocess.run(["git", "clone", repo_arg, str(target)], check=True)
    return target


def _checkout_for(repo: Path, sha: str, name: str) -> Path:
    if git(repo, "rev-parse", "HEAD").strip() == sha:
        return repo
    worktree = REPOS_DIR / f"{name}@{sha[:12]}"
    if not worktree.exists():
        git(repo, "worktree", "add", "--detach", str(worktree.resolve()), sha)
    return worktree


def _web_url(repo: Path) -> str | None:
    try:
        remote = git(repo, "remote", "get-url", "origin").strip()
    except subprocess.CalledProcessError:
        return None
    m = re.match(r"^(?:https?://|git@)([^/:]+)[/:](.+?)(?:\.git)?/?$", remote)
    return f"https://{m.group(1)}/{m.group(2)}" if m else None


def _slug(url: str | None) -> str | None:
    return "/".join(url.rstrip("/").split("/")[-2:]) if url else None
