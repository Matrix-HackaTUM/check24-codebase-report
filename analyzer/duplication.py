import hashlib
import re
from collections import defaultdict
from pathlib import Path

from analyzer.common import load_meta, read_json, write_json

WINDOW = 10
MIN_WINDOW_CHARS = 220
MAX_OCCURRENCES = 12
SKIP_PREFIXES = ("import ", "package ", "export * from", "//", "/*", "*", "@")
TRIVIAL = {"{", "}", "};", "});", ")", "(", ");", "},", "]", "];", "})", "}),", "return;", "break;", "else {", "} else {"}
STRING = re.compile(r"\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`")
SPACE = re.compile(r"\s+")
IDENTIFIER_LIST = re.compile(r"[\w.$]+,?")


def run(out: Path) -> dict:
    meta = load_meta(out)
    root = Path(meta["checkout"])
    files = sorted(f["file"] for f in read_json(out / "parse.json")["files"])
    lines = {f: _normalized(root / f) for f in files}
    clones = _clones(lines)
    per_file = _duplicated_lines(clones)
    total = sum(len(v) for v in lines.values())
    duplicated = sum(per_file.values())
    write_json(out / "duplication.json", {
        "window": WINDOW,
        "normalized_lines": total,
        "duplicated_lines": duplicated,
        "share": round(duplicated / total, 4) if total else 0.0,
        "files": dict(sorted(per_file.items())),
        "clones": clones,
    }, compact=True)
    return {
        "normalized_lines": total,
        "duplicated_lines": f"{duplicated:,} ({duplicated / total:.1%})" if total else "0",
        "clones": len(clones),
        "largest": [f"{c['lines']} lines: {c['a']['file'].rsplit('/', 1)[-1]} ↔ {c['b']['file'].rsplit('/', 1)[-1]}"
                    for c in clones[:5]],
    }


def _normalized(path: Path) -> list[tuple[str, int]]:
    out = []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return out
    for number, raw in enumerate(text.splitlines(), start=1):
        line = SPACE.sub(" ", raw.strip())
        if not line or line in TRIVIAL or line.startswith(SKIP_PREFIXES) or IDENTIFIER_LIST.fullmatch(line):
            continue
        out.append((STRING.sub('"S"', line), number))
    return out


def _clones(lines: dict[str, list[tuple[str, int]]]) -> list[dict]:
    windows: dict[bytes, list[tuple[str, int]]] = defaultdict(list)
    for file in sorted(lines):
        normalized = lines[file]
        for i in range(len(normalized) - WINDOW + 1):
            chunk = "\n".join(text for text, _ in normalized[i:i + WINDOW])
            if len(chunk) < MIN_WINDOW_CHARS:
                continue
            windows[hashlib.blake2b(chunk.encode(), digest_size=12).digest()].append((file, i))

    pairs: dict[tuple[str, str], set[tuple[int, int]]] = defaultdict(set)
    for occurrences in windows.values():
        if len(occurrences) < 2 or len(occurrences) > MAX_OCCURRENCES:
            continue
        for x in range(len(occurrences)):
            for y in range(x + 1, len(occurrences)):
                (fa, ia), (fb, ib) = occurrences[x], occurrences[y]
                if fa == fb and abs(ia - ib) < WINDOW:
                    continue
                pairs[(fa, fb)].add((ia, ib))

    clones = []
    for (fa, fb), starts in pairs.items():
        for ia, ib, run in _runs(sorted(starts)):
            la, lb = lines[fa], lines[fb]
            size = WINDOW + run - 1
            clones.append({
                "lines": size,
                "a": {"file": fa, "start_line": la[ia][1], "end_line": la[ia + size - 1][1]},
                "b": {"file": fb, "start_line": lb[ib][1], "end_line": lb[ib + size - 1][1]},
            })
    clones.sort(key=lambda c: (-c["lines"], c["a"]["file"], c["a"]["start_line"], c["b"]["file"], c["b"]["start_line"]))
    return clones


def _runs(starts: list[tuple[int, int]]):
    seen = set(starts)
    for ia, ib in starts:
        if (ia - 1, ib - 1) in seen:
            continue
        length = 1
        while (ia + length, ib + length) in seen:
            length += 1
        yield ia, ib, length


def _duplicated_lines(clones: list[dict]) -> dict[str, int]:
    covered: dict[str, set[int]] = defaultdict(set)
    for c in clones:
        for side in ("a", "b"):
            loc = c[side]
            covered[loc["file"]].update(range(loc["start_line"], loc["end_line"] + 1))
    return {f: len(v) for f, v in covered.items()}
