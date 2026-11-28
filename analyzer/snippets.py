import subprocess
from pathlib import Path

CONTEXT = 2
MAX_LINES = 16
MAX_WIDTH = 200


def build(root: Path, sha: str, findings: list[dict]) -> dict:
    spans = {f["id"]: [*f["locations"], *(f.get("llm_citations") or [])] for f in findings}
    files = sorted({loc["file"] for locs in spans.values() for loc in locs})
    text = _read_at(root, sha, files)
    out = {}
    for fid in sorted(spans):
        entries = {}
        for loc in spans[fid]:
            lines = text.get(loc["file"])
            if lines is None:
                continue
            key = f"{loc['file']}:{loc['start_line']}-{loc['end_line']}"
            entries[key] = _excerpt(lines, loc["start_line"], loc["end_line"])
        if entries:
            out[fid] = dict(sorted(entries.items()))
    return out


def _excerpt(lines: list[str], start: int, end: int) -> dict:
    first = max(1, start - CONTEXT)
    last = min(len(lines), end + CONTEXT, first + MAX_LINES - 1)
    return {
        "from": first,
        "lines": [line.rstrip()[:MAX_WIDTH] for line in lines[first - 1:last]],
        "more": max(0, end - last),
    }


def _read_at(root: Path, sha: str, files: list[str]) -> dict[str, list[str]]:
    if not files:
        return {}
    request = "".join(f"{sha}:{f}\n" for f in files).encode()
    raw = subprocess.run(["git", "-C", str(root), "cat-file", "--batch"], input=request,
                         capture_output=True, check=True).stdout
    result, pos = {}, 0
    for file in files:
        header_end = raw.index(b"\n", pos)
        header = raw[pos:header_end].split()
        pos = header_end + 1
        if len(header) < 3 or header[1] != b"blob":
            continue
        size = int(header[2])
        result[file] = raw[pos:pos + size].decode("utf-8", errors="replace").splitlines()
        pos += size + 1
    return result
