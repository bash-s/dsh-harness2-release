"""Tabulate bench.py evaluation records.

    python summarize_eval.py <out-root> [<out-root> ...]

Each record is one rollout written by ``bench.py evaluate``. Labels look like ``<arm>-r<N>``;
runs are grouped by ``<arm>``.
"""

import json
import re
import sys
from collections import defaultdict
from pathlib import Path


def _last_para(path: Path) -> str:
    if not path.is_file():
        return "(no answer.md)"
    paras = [p.strip() for p in re.split(r"\n\s*\n", path.read_text(encoding="utf-8", errors="replace")) if p.strip()]
    return paras[-1][:48] if paras else "(empty)"


def main() -> int:
    rows = []
    for root in map(Path, sys.argv[1:]):
        for p in sorted(root.glob("results/*.json"), key=lambda q: q.stat().st_mtime):
            try:
                r = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            rows.append(r)
    by_arm = defaultdict(list)
    for r in rows:
        arm = re.sub(r"-r\d+$", "", r["label"])
        by_arm[arm].append(r)
    print(f"{'run':<14} {'task':<13} {'result':<6} {'wall':>6}  failed / last paragraph")
    for r in rows:
        g = r.get("grader") or {}
        print(
            f"{r['label']:<14} {r['task_id']:<13} {'PASS' if g.get('passed') else 'FAIL':<6} "
            f"{r.get('wall_s', 0):>5.1f}s  {g.get('failed') or ''} "
            f"| {_last_para(Path(r['run_dir']) / 'workspace' / 'answer.md')!r}"
        )
    print()
    for task in sorted({r["task_id"] for r in rows}):
        for arm, rs in sorted(by_arm.items()):
            rs = [r for r in rs if r["task_id"] == task]
            if not rs:
                continue
            n = sum(1 for r in rs if (r.get("grader") or {}).get("passed"))
            print(f"  {task:<13} {arm:<10} {n}/{len(rs)} passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
