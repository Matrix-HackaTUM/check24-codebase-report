import json
import re
import subprocess
from collections import Counter
from pathlib import Path

ROOT_SHARE = 0.8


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


def common_root(paths: list[list[str]]) -> list[str]:
    root: list[str] = []
    while True:
        counts = Counter(p[len(root)] for p in paths if len(p) > len(root) and p[:len(root)] == root)
        if not counts:
            return root
        segment, n = min(counts.items(), key=lambda kv: (-kv[1], kv[0]))
        if n / len(paths) < ROOT_SHARE:
            return root
        root = root + [segment]


CODE_EXTENSIONS = (
    "java", "kt", "kts", "scala", "groovy", "ts", "tsx", "js", "jsx", "mjs", "cjs", "vue", "svelte", "html", "css",
    "scss", "sass", "less", "py", "go", "rs", "cs", "fs", "php", "rb", "swift", "m", "mm", "c", "cc", "cpp", "cxx",
    "h", "hpp", "dart", "ex", "exs", "erl", "lua", "hs", "clj", "ml", "jl", "r", "pl", "zig", "sol",
)
CODE_FILE = r"[\w./-]+\.(?:" + "|".join(sorted(CODE_EXTENSIONS, key=lambda e: (-len(e), e))) + r")(?![\w])"
LANG_KEYS = (
    "java", "ts", "python", "go", "kotlin", "rust", "csharp", "php", "ruby", "javascript", "scala", "swift", "cpp",
    "c", "dart", "elixir", "lua", "haskell", "objc", "clojure", "erlang", "ocaml", "julia", "r", "perl", "zig",
    "groovy", "elm", "fsharp", "solidity",
)
MODULE_PREFIX = "(?:" + "|".join(sorted(LANG_KEYS, key=lambda k: (-len(k), k))) + ")"


def is_code_file(path: str) -> bool:
    return path.rsplit(".", 1)[-1].lower() in CODE_EXTENSIONS if "." in path.rsplit("/", 1)[-1] else False
