import json
import subprocess
from pathlib import Path


def git(repo, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout


def write_json(path: Path, data, compact: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if compact:
        text = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    else:
        text = json.dumps(data, sort_keys=True, ensure_ascii=False, indent=2)
    path.write_text(text + "\n")


def read_json(path: Path):
    return json.loads(Path(path).read_text())


def load_meta(out: Path) -> dict:
    return read_json(out / "meta.json")


def update_stats(out: Path, **stats) -> None:
    meta = load_meta(out)
    meta.setdefault("stats", {}).update(stats)
    write_json(out / "meta.json", meta)
