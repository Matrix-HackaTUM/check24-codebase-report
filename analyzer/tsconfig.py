import json
import posixpath
import re
from dataclasses import dataclass, field
from pathlib import Path

TRAILING_COMMA = re.compile(r",(\s*[}\]])")


def load_jsonc(path: Path) -> dict:
    return json.loads(TRAILING_COMMA.sub(r"\1", _strip_comments(path.read_text(encoding="utf-8"))))


def _strip_comments(text: str) -> str:
    out = []
    i, n = 0, len(text)
    in_string = False
    while i < n:
        c = text[i]
        if in_string:
            out.append(c)
            if c == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 1
            elif c == '"':
                in_string = False
        elif c == '"':
            in_string = True
            out.append(c)
        elif text.startswith("//", i):
            while i < n and text[i] != "\n":
                i += 1
            continue
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            i = n if end == -1 else end + 2
            continue
        else:
            out.append(c)
        i += 1
    return "".join(out)


@dataclass
class TsConfig:
    dir: str
    base_url: str | None = None
    paths_base: str | None = None
    paths: list[tuple[str, list[str]]] = field(default_factory=list)

    def alias_candidates(self, spec: str) -> tuple[bool, list[str]]:
        for pattern, targets in self.paths:
            captured = _match(pattern, spec)
            if captured is None:
                continue
            return True, [posixpath.normpath(posixpath.join(self.paths_base, t.replace("*", captured))) for t in targets]
        return False, []


def _match(pattern: str, spec: str) -> str | None:
    if "*" not in pattern:
        return "" if pattern == spec else None
    prefix, suffix = pattern.split("*", 1)
    if spec.startswith(prefix) and spec.endswith(suffix) and len(spec) >= len(prefix) + len(suffix):
        return spec[len(prefix):len(spec) - len(suffix)]
    return None


def _pattern_rank(item: tuple[str, list[str]]) -> tuple[int, str]:
    pattern = item[0]
    return -len(pattern.split("*", 1)[0]), pattern


def load_tsconfig(root: Path, rel_path: str) -> TsConfig:
    options, defining = _merged_options(root, rel_path, set())
    config_dir = posixpath.dirname(rel_path)
    cfg = TsConfig(dir=config_dir)
    if "baseUrl" in options:
        cfg.base_url = posixpath.normpath(posixpath.join(defining["baseUrl"], options["baseUrl"]))
    if "paths" in options:
        cfg.paths_base = cfg.base_url or defining["paths"]
        cfg.paths = sorted(options["paths"].items(), key=_pattern_rank)
    return cfg


def _merged_options(root: Path, rel_path: str, seen: set) -> tuple[dict, dict]:
    if rel_path in seen or not (root / rel_path).is_file():
        return {}, {}
    seen.add(rel_path)
    data = load_jsonc(root / rel_path)
    options: dict = {}
    defining: dict = {}
    parents = data.get("extends") or []
    for parent in [parents] if isinstance(parents, str) else parents:
        if parent.startswith("."):
            parent_path = posixpath.normpath(posixpath.join(posixpath.dirname(rel_path), parent))
            if not parent_path.endswith(".json"):
                parent_path += ".json"
            p_opts, p_def = _merged_options(root, parent_path, seen)
            options.update(p_opts)
            defining.update(p_def)
    own = data.get("compilerOptions") or {}
    for key in ("baseUrl", "paths"):
        if key in own:
            options[key] = own[key]
            defining[key] = posixpath.dirname(rel_path)
    return options, defining
