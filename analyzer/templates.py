import posixpath
import re
from pathlib import Path

TAG = re.compile(r"<([a-zA-Z][\w-]*)([^<>]*)")
QUOTED = re.compile(r"\"[^\"]*\"|'[^']*'")
WORD = re.compile(r"[a-zA-Z][\w-]*")
PIPE = re.compile(r"(?<!\|)\|(?!\|)\s*([a-zA-Z_]\w*)")
SELECTOR_ELEMENT = re.compile(r"^([a-zA-Z][\w-]*)")
SELECTOR_ATTRIBUTE = re.compile(r"\[([\w-]+)(?:[~|^$*]?=[^\]]*)?\]")


class TemplateIndex:
    def __init__(self, ts_files: dict[str, dict]):
        self.tags: dict[str, str] = {}
        self.attributes: dict[str, list[tuple[frozenset, str | None, str]]] = {}
        self.pipes: dict[str, str] = {}
        for file in sorted(ts_files):
            for t in ts_files[file]["types"]:
                meta = t.get("angular")
                if meta:
                    self._add(file, meta)

    def _add(self, file: str, meta: dict) -> None:
        if meta["decorator"] == "Pipe" and meta.get("name"):
            self.pipes.setdefault(meta["name"], file)
        for part in (meta.get("selector") or "").split(","):
            part = part.strip()
            attributes = SELECTOR_ATTRIBUTE.findall(part)
            element = SELECTOR_ELEMENT.match(part)
            if attributes:
                rule = (frozenset(attributes), element.group(1) if element else None, file)
                for name in attributes:
                    self.attributes.setdefault(name, []).append(rule)
            elif element and "-" in element.group(1):
                self.tags.setdefault(element.group(1), file)

    def usages(self, html: str, first_line: int = 1) -> list[tuple[str, int, str]]:
        found: dict[str, tuple[int, str]] = {}

        def hit(target: str | None, pos: int, token: str) -> None:
            if target and target not in found:
                found[target] = (first_line + html.count("\n", 0, pos), token)

        for m in TAG.finditer(html):
            tag = m.group(1)
            hit(self.tags.get(tag), m.start(), f"<{tag}>")
            words = set(WORD.findall(QUOTED.sub("", m.group(2))))
            for word in sorted(words):
                for required, element, file in self.attributes.get(word, []):
                    if required <= words and (element is None or element == tag):
                        hit(file, m.start(), f"[{word}]")
        for m in PIPE.finditer(html):
            hit(self.pipes.get(m.group(1)), m.start(), f"| {m.group(1)}")
        return sorted((target, line, token) for target, (line, token) in found.items())


def template_edges(file: str, types: list[dict], index: TemplateIndex, root: Path,
                   repo_paths: set[str]) -> list[dict]:
    edges = []
    for t in types:
        meta = t.get("angular")
        if not meta or meta["decorator"] != "Component":
            continue
        if meta.get("templateUrl"):
            html_path = posixpath.normpath(posixpath.join(posixpath.dirname(file), meta["templateUrl"]))
            if html_path not in repo_paths:
                continue
            html = (root / html_path).read_text(encoding="utf-8", errors="replace")
            first_line = 1
        elif meta.get("template"):
            html_path, html, first_line = file, meta["template"], meta.get("template_line", 1)
        else:
            continue
        for target, line, token in index.usages(html, first_line):
            if target != file:
                edges.append({"spec": token, "line": line, "kind": "template", "status": "internal",
                              "target": target, "file": html_path})
    return edges


def companions(file: str, types: list[dict], repo_paths: set[str]) -> list[str]:
    found = set()
    for t in types:
        meta = t.get("angular")
        if not meta or meta["decorator"] != "Component":
            continue
        urls = [meta.get("templateUrl"), meta.get("styleUrl"), *meta.get("styleUrls", [])]
        for url in filter(None, urls):
            path = posixpath.normpath(posixpath.join(posixpath.dirname(file), url))
            if path in repo_paths and path != file:
                found.add(path)
    return sorted(found)
