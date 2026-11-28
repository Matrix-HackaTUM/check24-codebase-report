import sys
from pathlib import Path

from analyzer import cli
from analyzer.common import git, load_meta
from analyzer.history import AI_ERA_CUTOFF

BEFORE_STAGES = ("clone", "inventory", "parse", "history", "graph", "duplication", "findings")


def main(name: str) -> None:
    out = Path("out") / name
    meta = load_meta(out)
    root = Path(meta["checkout"])
    sha = git(root, "rev-list", "-1", "--first-parent", f"--before={AI_ERA_CUTOFF}", meta["sha"]).strip()
    if not sha:
        raise SystemExit(f"{name} has no commit before {AI_ERA_CUTOFF}")
    print(f"{name}: before snapshot at {sha[:10]} (last mainline commit before {AI_ERA_CUTOFF})")
    for stage in BEFORE_STAGES:
        cli.main([str(root), "--out", f"out/{name}-before/", "--stage", stage, "--rev", sha])


if __name__ == "__main__":
    main(sys.argv[1])
