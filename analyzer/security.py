import re
from collections import Counter

from analyzer.parsers import AUTH_ANNOTATION

CONVENTION_SHARE = 0.8
PUBLIC_PATH = re.compile(r"(^|/)(noauth|public|\.well-known)(/|$)")
TOKEN_PATH = re.compile(r"\{[^}]*(token|key|secret)[^}]*\}", re.IGNORECASE)
MUTATING = {"POST", "PUT", "DELETE", "PATCH"}


def endpoints(parsed: list[dict]) -> tuple[list[dict], dict]:
    records = []
    for f in parsed:
        for t in f["types"]:
            class_auth = [a for a in t.get("annotations", []) if AUTH_ANNOTATION.match(a)]
            for e in t.get("endpoints", []):
                path = _join(t.get("web_path"), e["path"])
                auth = sorted(set(e["auth"]) | set(class_auth))
                if auth:
                    status = "annotated"
                elif PUBLIC_PATH.search(path):
                    status = "public-path"
                elif TOKEN_PATH.search(path):
                    status = "token-path"
                elif e["check"]:
                    status = "checked"
                else:
                    status = "undeclared"
                records.append({
                    "file": f["file"], "class": t["name"], "name": e["name"], "line": e["line"],
                    "start_line": e["start_line"], "end_line": e["end_line"], "verb": e["verb"], "path": path,
                    "status": status, "auth": auth, "check": e["check"],
                })
    records.sort(key=lambda r: (r["file"], r["start_line"], r["name"]))
    return records, _summary(records)


def _join(base: str | None, path: str | None) -> str:
    parts = [p.strip("/") for p in (base, path) if p and p.strip("/")]
    return "/" + "/".join(parts)


def _summary(records: list[dict]) -> dict:
    status = Counter(r["status"] for r in records)
    total = len(records)
    share = status["annotated"] / total if total else 0.0
    names = Counter(a for r in records for a in r["auth"])
    return {
        "endpoints": total,
        "annotated": status["annotated"],
        "public_path": status["public-path"],
        "token_path": status["token-path"],
        "checked": status["checked"],
        "undeclared": status["undeclared"],
        "annotated_share": round(share, 4),
        "convention": "annotations" if total and share >= CONVENTION_SHARE else "code",
        "annotations": [{"name": n, "count": c} for n, c in sorted(names.items(), key=lambda kv: (-kv[1], kv[0]))[:6]],
    }
