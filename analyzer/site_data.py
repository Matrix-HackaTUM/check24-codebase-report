import shutil
import sys
from pathlib import Path

FILES = ("meta.json", "findings.json", "graph.json", "treemap.json", "report.md", "drift.json", "functions.json", "duplication.json", "endpoints.json", "snippets.json", "orientation.json", "summary.json")


def main(out_root: str = "out", target: str = "web/public/data") -> None:
    src, dst = Path(out_root), Path(target)
    dst.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src / "index.json", dst / "index.json")
    repos = [p for p in src.iterdir() if (p / "findings.json").is_file() and not p.name.endswith("-before")]
    for repo in sorted(repos):
        (dst / repo.name).mkdir(exist_ok=True)
        for name in FILES:
            if (repo / name).is_file():
                shutil.copy2(repo / name, dst / repo.name / name)
        print(f"copied {repo.name}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
