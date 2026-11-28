import json
import sys
from pathlib import Path

VOLATILE_KEYS = {"analyzed_at"}


def _canonical(path: Path) -> str:
    data = json.loads(path.read_text())
    if isinstance(data, dict):
        data = {k: v for k, v in data.items() if k not in VOLATILE_KEYS}
    return json.dumps(data, sort_keys=True)


def main(a: str, b: str) -> int:
    left, right = Path(a), Path(b)
    names = sorted({p.name for p in left.glob("*.json")} | {p.name for p in right.glob("*.json")})
    failed = []
    for name in names:
        if not (left / name).exists() or not (right / name).exists():
            failed.append(f"{name}: missing on one side")
        elif _canonical(left / name) != _canonical(right / name):
            failed.append(f"{name}: differs")
        else:
            print(f"ok    {name}")
    for line in failed:
        print(f"FAIL  {line}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
