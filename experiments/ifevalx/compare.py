#!/usr/bin/env python
"""Compare two or more arms of a screening, honestly.

    python compare.py --results <dir>/results.jsonl --labels base,final [--tasks "xte-*"]
    python compare.py --results <dir>/results.jsonl --pool base,base2=base --labels base,final

An arm is the part of a record's label before ``-r`` (``base-r2`` belongs to ``base``); ``--pool``
folds repeatable measurements of one harness into a single arm. The
rollouts of one task are not independent of each other, so the difference between two arms gets
a confidence interval from a bootstrap over tasks, not over rollouts; and a task counts as
improved or worsened only when its pass counts differ. Rollouts whose ruling is unknown are left
out of every denominator.
"""

from __future__ import annotations

import argparse
import collections
import fnmatch
import json
import random
from pathlib import Path


def load(paths: list[str], labels: set[str], pattern: str, pool: dict[str, str]) -> list[dict]:
    rows: list[dict] = []
    for p in paths:
        for line in Path(p).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            arm = str(r.get("label", "")).rsplit("-r", 1)[0]
            arm = pool.get(arm, arm)
            if (not labels or arm in labels) and fnmatch.fnmatch(str(r.get("task_id")), pattern):
                r["arm"] = arm
                rows.append(r)
    return rows


def rate(rows: list[dict]) -> tuple[int, int]:
    known = [r for r in rows if r.get("passed") is not None]
    return sum(1 for r in known if r["passed"] is True), len(known)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", action="append", required=True)
    ap.add_argument("--labels", default="", help="arms to compare, comma separated; default: all found")
    ap.add_argument("--tasks", default="*", help="task id glob")
    ap.add_argument("--pool", action="append", default=[], help="count arms as one: base,base2=base")
    ap.add_argument("--resamples", type=int, default=10000)
    ap.add_argument("--per-task", action="store_true", help="print every task's pass counts")
    args = ap.parse_args()

    pool: dict[str, str] = {}
    for spec in args.pool:
        names, _, one = spec.partition("=")
        for name in names.split(","):
            pool[name.strip()] = one.strip() or names.split(",")[0].strip()
    rows = load(args.results, {x for x in args.labels.split(",") if x}, args.tasks, pool)
    by_arm: dict[str, list[dict]] = collections.defaultdict(list)
    for r in rows:
        by_arm[r["arm"]].append(r)
    arms = sorted(by_arm)
    if not arms:
        raise SystemExit("no records match")
    known_total = [r for a in arms for r in by_arm[a] if r.get("passed") is not None]
    unknown = sum(1 for a in arms for r in by_arm[a] if r.get("passed") is None)
    print(f"tasks: {len({r['task_id'] for r in rows})}; rollouts with a ruling: {len(known_total)}; unknown: {unknown}")
    for a in arms:
        p, n = rate(by_arm[a])
        print(f"  {a:<12} {p:>4}/{n:<4} = {p / n:.1%}" if n else f"  {a:<12} no ruled rollouts")

    table: dict[str, dict[str, list[int]]] = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
    for a in arms:
        for r in by_arm[a]:
            if r.get("passed") is not None:
                cell = table[r["task_id"]][a]
                cell[1] += 1
                cell[0] += r["passed"] is True
    if len(arms) == 2:
        a, b = arms
        tasks = sorted(t for t in table if table[t][a][1] and table[t][b][1])
        diff = lambda t: table[t][b][0] / table[t][b][1] - table[t][a][0] / table[t][a][1]  # noqa: E731
        better = [t for t in tasks if diff(t) > 0]
        worse = [t for t in tasks if diff(t) < 0]
        mean = sum(map(diff, tasks)) / len(tasks)
        rng = random.Random(0)
        boots = sorted(
            (lambda s: sum(s) / len(s))([diff(rng.choice(tasks)) for _ in tasks]) for _ in range(args.resamples)
        )
        lo, hi = boots[int(0.025 * len(boots))], boots[int(0.975 * len(boots))]
        share = sum(1 for x in boots if x <= 0) / len(boots)
        print(f"\n{b} minus {a}, per task: {mean:+.1%}  (bootstrap over {len(tasks)} tasks, 95% CI {lo:+.1%} .. {hi:+.1%};"
              f" {share:.1%} of resamples are not above zero)")
        print(f"  tasks better under {b}: {len(better)}; worse: {len(worse)}; same: {len(tasks) - len(better) - len(worse)}")
        if args.per_task:
            print(f"  {'task':<10} {a:>10} {b:>10}")
            for t in tasks:
                print(f"  {t:<10} {table[t][a][0]:>4}/{table[t][a][1]:<5} {table[t][b][0]:>4}/{table[t][b][1]:<5}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
