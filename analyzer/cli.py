import argparse
import time
from pathlib import Path

from analyzer import (clone, describe, drift, duplication, export, findings, graph, history, inventory, judge, parse,
                      summary)
from analyzer.llm import LLMError

STAGES = ("clone", "inventory", "parse", "history", "graph", "duplication", "findings", "judge", "describe", "drift",
          "summary", "export")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="analyzer", description="Analyze a repository into JSON for the frontend.")
    ap.add_argument("repo", help="git URL or local path")
    ap.add_argument("--out", required=True, type=Path, help="output dir, e.g. out/artemis/")
    ap.add_argument("--stage", choices=(*STAGES, "all"), default="all")
    ap.add_argument("--rev", default="HEAD", help="commit to analyze (default: HEAD)")
    ap.add_argument("--jobs", type=int, default=None, help="parser processes (default: CPU count)")
    ap.add_argument("--dry-run", action="store_true", help="judge: build prompts but call no LLM")
    args = ap.parse_args(argv)

    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    stages = STAGES if args.stage == "all" else (args.stage,)
    runners = {
        "clone": lambda: clone.run(args.repo, out, args.rev),
        "inventory": lambda: inventory.run(out),
        "parse": lambda: parse.run(out, args.jobs),
        "history": lambda: history.run(out),
        "graph": lambda: graph.run(out),
        "duplication": lambda: duplication.run(out),
        "findings": lambda: findings.run(out),
        "judge": lambda: judge.run(out, args.dry_run),
        "describe": lambda: describe.run(out, args.dry_run),
        "drift": lambda: drift.run(out, args.dry_run),
        "summary": lambda: summary.run(out, args.dry_run),
        "export": lambda: export.run(out),
    }

    timings = {}
    for name in stages:
        start = time.perf_counter()
        try:
            result = runners[name]()
        except LLMError as e:
            result = {"skipped": str(e)}
        timings[name] = time.perf_counter() - start
        _print_stage(name, result, timings[name])

    print("\ntime per stage: " + ", ".join(f"{n} {t:.1f}s" for n, t in timings.items())
          + f" | total {sum(timings.values()):.1f}s")


def _print_stage(name: str, result: dict, seconds: float) -> None:
    print(f"\n== {name} ({seconds:.1f}s)")
    sample = result.pop("unresolved_ts_sample", None)
    for key, value in result.items():
        if isinstance(value, list):
            print(f"  {key}:")
            for item in value:
                print(f"    {item}")
        else:
            print(f"  {key}: {value}")
    if sample:
        print("  unresolved TS sample:")
        for item in sample:
            print(f"    {item['count']:>5}  {item['spec']}  (e.g. {item['example']})")
