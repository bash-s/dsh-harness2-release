#!/usr/bin/env python
"""Local micro-benchmark harness for dsh-harness2-upstream.

A task directory has this layout:
    task.md          the task text handed to the DSH rollout
    workspace/       source files copied into each rollout workspace
    grader.py        defines grade(workspace: Path) -> dict with at least {"passed": bool}

`baseline` runs the plain base harness (the same default AGENTS.md that
Harness2 starts from) through the upstream adapter.  This lets us screen tasks
for genuine base failures before spending refinement tokens.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
import time
from pathlib import Path

BENCH = Path(__file__).resolve().parent
AGENT_ROOT = BENCH.parent
# The adaptation layer: a sibling checkout under the name it had where this was built, or the
# repository that holds this bench.
REPO = next((p for p in (AGENT_ROOT / "dsh-harness2-upstream", AGENT_ROOT) if (p / "harness2_dsh").is_dir()),
            AGENT_ROOT / "dsh-harness2-upstream")
# The DSH CLI of the machine this was built on; anywhere else, leave it to the adapter's own search.
DSH_CLI = Path(os.environ.get("HARNESS2_DSH_CLI") or r"D:\dsh\resources\runtime\cli\bin\dsh.cmd")
DSH_CLI_ARG = str(DSH_CLI) if DSH_CLI.is_file() else ""

if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))


def load_grader(task_dir: Path):
    path = task_dir / "grader.py"
    spec = importlib.util.spec_from_file_location(
        "harness2_bench_grader_" + task_dir.name.replace("-", "_"), path
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module.grade


def grade_task(task_dir: Path, workspace: Path) -> dict:
    grade = load_grader(task_dir)
    result = grade(Path(workspace))
    if not isinstance(result, dict):
        raise TypeError("grader must return a dict")
    result.setdefault("passed", False)
    result["score"] = 1.0 if result["passed"] else 0.0
    return result


def cmd_grade(args) -> int:
    result = grade_task(Path(args.task_dir), Path(args.workspace))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["passed"] else 1


def _run_and_grade(task_dir: Path, harness_dir: Path, *, label: str, timeout: int,
                   out_root: Path, domain: str) -> dict:
    from harness2_dsh.adapter import DshTaskAdapter

    task_dir = Path(task_dir).resolve()
    task_id = task_dir.name
    task_text = (task_dir / "task.md").read_text(encoding="utf-8")
    out_root = Path(out_root).resolve()
    out_root.mkdir(parents=True, exist_ok=True)
    adapter = DshTaskAdapter(
        runs_root=out_root,
        task_text=task_text,
        source_dir=task_dir / "workspace",
        task_id=task_id,
        domain=domain or "bench",
        timeout=timeout,
        dsh_profile="harness2",
        dsh_cli=DSH_CLI_ARG,
    )
    run_id = f"{task_id}-{label}-{time.time_ns()}"
    start = time.time()
    run_dir = adapter.execute(task_id, Path(harness_dir), run_id)
    wall = round(time.time() - start, 1)
    graded = grade_task(task_dir, run_dir / "workspace")
    record = {
        "task_id": task_id,
        "label": label,
        "harness_dir": str(harness_dir),
        "run_id": run_id,
        "run_dir": str(run_dir),
        "wall_s": wall,
        "grader": graded,
        "done": json.loads((run_dir / "done.json").read_text(encoding="utf-8"))
        if (run_dir / "done.json").is_file()
        else None,
    }
    results_dir = out_root / "results"
    results_dir.mkdir(exist_ok=True)
    (results_dir / f"{run_id}.json").write_text(
        json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return record


def cmd_baseline(args) -> int:
    task_dir = Path(args.task_dir).resolve()
    out_root = Path(args.out_root).resolve()
    from harness2_dsh.adapter import DshTaskAdapter
    adapter = DshTaskAdapter(
        runs_root=out_root,
        task_text=(task_dir / "task.md").read_text(encoding="utf-8"),
        source_dir=task_dir / "workspace",
        task_id=task_dir.name,
        domain=args.domain or "bench",
        timeout=args.timeout,
        dsh_profile="harness2",
        dsh_cli=DSH_CLI_ARG,
    )
    record = _run_and_grade(task_dir, adapter.base_harness(), label=args.label,
                            timeout=args.timeout, out_root=out_root, domain=args.domain)
    print(json.dumps({**record, "done": None}, ensure_ascii=False, indent=2))
    return 0 if record["grader"]["passed"] else 1


def cmd_evaluate(args) -> int:
    task_dir = Path(args.task_dir).resolve()
    out_root = Path(args.out_root).resolve()
    records = []
    for i in range(args.repeats):
        record = _run_and_grade(task_dir, Path(args.harness_dir), label=f"{args.label}-r{i + 1}",
                                timeout=args.timeout, out_root=out_root, domain=args.domain)
        records.append(record)
        print(f"[{i + 1}/{args.repeats}] {record['run_id']}: "
              f"{'PASS' if record['grader']['passed'] else 'FAIL'} "
              f"({record['wall_s']}s; failed={record['grader']['failed']})", flush=True)
    passed = sum(1 for r in records if r["grader"]["passed"])
    summary = {
        "task_id": task_dir.name,
        "harness_dir": str(Path(args.harness_dir).resolve()),
        "label": args.label,
        "passed": passed,
        "total": args.repeats,
        "runs": [
            {"run_id": r["run_id"], "passed": r["grader"]["passed"], "failed": r["grader"]["failed"]}
            for r in records
        ],
    }
    out_root.mkdir(parents=True, exist_ok=True)
    (out_root / f"summary-{args.label}.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if passed == args.repeats else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("grade", help="grade one workspace for a task")
    p.add_argument("task_dir")
    p.add_argument("workspace")
    p.set_defaults(fn=cmd_grade)

    p = sub.add_parser("baseline", help="run one base-harness rollout and grade it")
    p.add_argument("task_dir")
    p.add_argument("--label", default="base")
    p.add_argument("--timeout", type=int, default=300)
    p.add_argument("--out-root", default=str(BENCH / "runs" / "baseline-screening"))
    p.add_argument("--domain", default="")
    p.set_defaults(fn=cmd_baseline)

    p = sub.add_parser("evaluate", help="repeat one harness N times on a task and grade")
    p.add_argument("task_dir")
    p.add_argument("--harness-dir", required=True)
    p.add_argument("--label", default="eval")
    p.add_argument("--repeats", type=int, default=1)
    p.add_argument("--timeout", type=int, default=300)
    p.add_argument("--out-root", default=str(BENCH / "runs" / "evaluate"))
    p.add_argument("--domain", default="")
    p.set_defaults(fn=cmd_evaluate)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
