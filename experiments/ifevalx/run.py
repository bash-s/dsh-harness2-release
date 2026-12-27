#!/usr/bin/env python
"""Run ifeval-x tasks outside the improvement loop: screening and held-out evaluation, and the
closed loop itself over a train split.

    python run.py screen --tasks "xte-*" --repeats 3 --harness base --label base --out <dir> --workers 3
    python run.py train  --tasks "xtr-*" --work <dir> --screen-results <xtr base screening>/results.jsonl \
                         --solvable <oracle dir>/solvable.jsonl --recheck 2

A screening rollout is one DSH headless session on a fresh copy of the task's empty workspace
with the given harness materialised into it, graded by the task's own grader in the verifier
subprocess. Results are appended to ``<out>/results.jsonl``.

``train`` runs ``harness2_dsh.cli run`` task by task over the split, one domain for all of them
so the experience library accumulates. Tasks whose base rollout passed in the screening are
anchors: they skip the loop, and every adoption is re-checked on the latest of them -- on the
ones the base passed every time, when ``--recheck`` has found which those are.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

BENCH = Path(__file__).resolve().parent.parent  # this repository: ifevalx/, tasks/, instruction_following_eval/


def _plugin_root() -> Path:
    """Where the adaptation layer lives: ``HARNESS2_DSH_ROOT``, a sibling checkout under the name
    it had where this was built, or the repository that holds this one."""
    for cand in (os.environ.get("HARNESS2_DSH_ROOT"), BENCH.parent / "dsh-harness2-upstream", BENCH.parent):
        if cand and (Path(cand) / "harness2_dsh").is_dir():
            return Path(cand)
    return BENCH.parent / "dsh-harness2-upstream"


REPO = _plugin_root()
# A DSH CLI that is not where this machine keeps it: set HARNESS2_DSH_CLI, or leave it to the
# adapter, which looks next to the DSH executable, in the DSH_CLI variable, then on PATH.
DSH_CLI = os.environ.get("HARNESS2_DSH_CLI") or r"D:\dsh\resources\runtime\cli\bin\dsh.cmd"
if not Path(DSH_CLI).is_file():
    DSH_CLI = ""
PROFILE = os.environ.get("HARNESS2_DSH_PROFILE", "harness2")

if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

_lock = threading.Lock()


def task_dirs(pattern: str) -> list[Path]:
    root = BENCH / "tasks"
    out = [p for p in sorted(root.iterdir()) if p.is_dir() and (p / "grader.py").is_file()
           and fnmatch.fnmatch(p.name, pattern)]
    if not out:
        raise SystemExit(f"no task directory matches {pattern!r} under {root}")
    return out


def one_rollout(task_dir: Path, harness: str, label: str, out: Path, timeout: int) -> dict:
    """One rollout of one task under one harness, graded; never raises."""
    from harness2_dsh.adapter import DshTaskAdapter

    task_id = task_dir.name
    run_id = f"{task_id}-{label}-{time.time_ns()}"
    t0 = time.time()
    record = {"task_id": task_id, "label": label, "harness": harness, "run_id": run_id}
    try:
        adapter = DshTaskAdapter(
            runs_root=out,
            task_text=(task_dir / "task.md").read_text(encoding="utf-8").strip(),
            source_dir=task_dir / "workspace",
            task_id=task_id,
            domain="ifevalx-screen",
            timeout=timeout,
            dsh_profile=PROFILE,
            dsh_cli=DSH_CLI,
            verifier=str(task_dir / "grader.py"),
            verify_timeout=180,
        )
        hdir = adapter.base_harness() if harness == "base" else Path(harness)
        rd = adapter.execute(task_id, hdir, run_id)
        ruling = adapter.verification(rd)
        record.update(
            run_dir=str(rd),
            passed=ruling.get("passed"),
            failed=ruling.get("failed") or [],
            error=ruling.get("error") or "",
            done=json.loads((rd / "done.json").read_text(encoding="utf-8")) if (rd / "done.json").is_file() else {},
        )
    except Exception as exc:  # a broken rollout is a recorded outcome, not a crashed screen
        record.update(passed=None, failed=[], error=f"{type(exc).__name__}: {exc}"[:400])
    record["wall_s"] = round(time.time() - t0, 1)
    with _lock:
        with (out / "results.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        flag = {True: "PASS", False: "FAIL"}.get(record.get("passed"), "????")
        print(f"{flag} {task_id:<10} {label:<10} {record['wall_s']:>6.1f}s "
              f"{'; '.join(f.split(':')[0] for f in record['failed']) or record.get('error', '')[:80]}",
              flush=True)
    return record


def screen(args) -> int:
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    jobs = [(td, f"{args.label}-r{i + 1}") for td in task_dirs(args.tasks) for i in range(args.repeats)]
    if args.shuffle:
        import random

        random.Random(args.shuffle).shuffle(jobs)
    print(f"{len(jobs)} rollouts over {len(set(j[0] for j in jobs))} tasks, "
          f"{args.workers} at a time, harness={args.harness}", flush=True)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(one_rollout, td, args.harness, lbl, out, args.timeout) for td, lbl in jobs]
        records = [f.result() for f in as_completed(futs)]
    by_task: dict[str, list] = {}
    for r in records:
        by_task.setdefault(r["task_id"], []).append(r)
    n_pass = sum(1 for r in records if r.get("passed") is True)
    n_unknown = sum(1 for r in records if r.get("passed") is None)
    print(f"\n{n_pass}/{len(records)} rollouts passed ({n_unknown} unknown)", flush=True)
    for tid in sorted(by_task):
        rs = by_task[tid]
        print(f"  {tid:<10} {sum(1 for r in rs if r.get('passed') is True)}/{len(rs)}"
              + ("" if n_unknown == 0 else f"  unknown={sum(1 for r in rs if r.get('passed') is None)}"))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("screen")
    p.add_argument("--tasks", required=True, help="name glob under the bench tasks directory")
    p.add_argument("--repeats", type=int, default=1)
    p.add_argument("--harness", required=True, help="'base' or a harness directory")
    p.add_argument("--label", default="run")
    p.add_argument("--out", required=True)
    p.add_argument("--workers", type=int, default=3)
    p.add_argument("--timeout", type=int, default=300)
    p.add_argument("--shuffle", type=int, default=0, help="seed; shuffles the rollout order")
    p.set_defaults(fn=screen)

    t = sub.add_parser("train", help="run the closed loop over the train split, in order, one domain")
    t.add_argument("--tasks", required=True)
    t.add_argument("--work", required=True, help="a staging directory away from the bench")
    t.add_argument("--domain", default="ifevalx-train")
    t.add_argument("--screen-results", default="", help="results.jsonl of the base screening; tasks whose base "
                                                     "rollout passed there become anchors and skip the loop")
    t.add_argument("--solvable", default="", help="solvable.jsonl of ifevalx/solvable.py; a task it never solved "
                                                 "is left out of the loop and of the anchors")
    t.add_argument("--limit", type=int, default=0, help="stop after this many loop runs")
    t.add_argument("--k", type=int, default=1)
    t.add_argument("--recheck", type=int, default=0, help="run the base harness this many more times on every "
                                                        "anchor first; only anchors it passes every time gate adoption")
    t.add_argument("--workers", type=int, default=3, help="screening rollouts at a time (the loop itself is sequential)")
    t.add_argument("--timeout", type=int, default=300, help="per-rollout seconds")
    t.set_defaults(fn=train)
    args = ap.parse_args()
    return args.fn(args)


# ---- the closed loop over a train split -------------------------------------------------------

def _stage_verifier(task_dirs: list[Path], work: Path) -> dict[str, Path]:
    """Copy the checker library and each task's grader into the staging directory, so a loop run
    never has to point a proposer at the bench (which holds earlier harnesses and results)."""
    import shutil

    lib = work / "verifier" / "instruction_following_eval"
    lib.mkdir(parents=True, exist_ok=True)
    for f in sorted((BENCH / "instruction_following_eval").glob("*.py")):
        shutil.copy2(f, lib / f.name)
    out = {}
    for td in task_dirs:
        dst = work / "verifier" / "tasks" / td.name
        dst.mkdir(parents=True, exist_ok=True)
        for name in ("grader.py", "meta.json"):
            shutil.copy2(td / name, dst / name)
        out[td.name] = dst / "grader.py"
    return out


def _tags(task_dir: Path) -> list[str]:
    """What a task exercises, so the gate can pick anchors that cover the rare things: each
    constraint, with the value a rule could be written against where there is one."""
    try:
        meta = json.loads((task_dir / "meta.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    out = []
    for c in meta.get("constraints") or []:
        kw = c.get("kwargs") or {}
        value = (kw.get("section_spliter") or kw.get("capital_relation") or kw.get("relation")
                 or kw.get("let_relation") or "")
        out.append(str(c.get("id", "")).split(":")[-1] + (f":{value}" if value else ""))
    return out


def _anchor(task_dir: Path, verifier: Path) -> dict:
    return {
        "task_id": task_dir.name,
        "task": (task_dir / "task.md").read_text(encoding="utf-8").strip(),
        "workspace": (task_dir / "workspace").as_posix(),
        "verifier": verifier.as_posix(),
        "base_accepted": True,
        "base_passes": 1,  # raised by ``--recheck``: one pass says little on a task with noise in it
        "tags": _tags(task_dir),
    }


def train(args) -> int:
    import shutil
    import subprocess

    work = Path(args.work).resolve()
    (work / "jobs").mkdir(parents=True, exist_ok=True)
    (work / "adopted").mkdir(parents=True, exist_ok=True)
    (work / "logs").mkdir(parents=True, exist_ok=True)
    runs_root = work / "runs"
    dirs = task_dirs(args.tasks)
    graders = _stage_verifier(dirs, work)

    ledger_path = work / "ledger.json"
    ledger = json.loads(ledger_path.read_text(encoding="utf-8")) if ledger_path.is_file() else {"anchors": [], "runs": {}}
    done = {a["task_id"] for a in ledger["anchors"]}
    by_name = {td.name: td for td in dirs}
    if args.screen_results and not done:
        for line in Path(args.screen_results).read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r["task_id"] in graders and r.get("passed") is True and r["task_id"] not in done:
                ledger["anchors"].append(_anchor(by_name[r["task_id"]], graders[r["task_id"]]))
                done.add(r["task_id"])
    # A task the solver could not do with the checker in hand is not something a harness can be
    # judged on: it stays out of the loop and out of the anchors.
    unsolvable: set[str] = set()
    if args.solvable and Path(args.solvable).is_file():
        solved: dict[str, bool] = {}
        for line in Path(args.solvable).read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            solved[r["task_id"]] = solved.get(r["task_id"]) or r.get("passed") is True
        unsolvable = {tid for tid, ok in solved.items() if not ok and tid in by_name}
        ledger["anchors"] = [a for a in ledger["anchors"] if a["task_id"] not in unsolvable]
        done -= unsolvable
        for tid in sorted(unsolvable):
            ledger["runs"].setdefault(tid, {})["skipped"] = "never solved by the checker-in-hand solver"
    anchors_path = work / "anchors.json"

    def save() -> None:
        ledger_path.write_text(json.dumps(ledger, ensure_ascii=False, indent=1), encoding="utf-8")
        anchors_path.write_text(json.dumps(ledger["anchors"], ensure_ascii=False, indent=1), encoding="utf-8")

    # The gate is only as good as its anchors. A task the base harness passed once may still fail
    # one rollout in three, and every adoption would then be stopped by its noise; so the base is
    # run again on each anchor and only the ones it passes every time carry the gate.
    if args.recheck and ledger.get("rechecked", 0) < args.recheck:
        todo = [by_name[a["task_id"]] for a in ledger["anchors"] if a.get("base_passes", 1) <= 1]
        if todo:
            print(f"re-running the base harness on {len(todo)} anchors, {args.recheck} more times each", flush=True)
            with ThreadPoolExecutor(max_workers=args.workers) as pool:
                records = [f.result() for f in as_completed([
                    pool.submit(one_rollout, td, "base", f"base-recheck{i + 1}", work / "recheck", args.timeout)
                    for td in todo for i in range(args.recheck)
                ])]
            again: dict[str, int] = {}
            for r in records:
                again[r["task_id"]] = again.get(r["task_id"], 0) + (r.get("passed") is True)
            for a in ledger["anchors"]:
                a["base_passes"] = 1 + again.get(a["task_id"], 0)
        ledger["rechecked"] = args.recheck
        save()
        steady = sorted(a["task_id"] for a in ledger["anchors"] if a["base_passes"] > args.recheck)
        spread: dict[str, list[str]] = {}
        for a in ledger["anchors"]:
            spread.setdefault(str(a["base_passes"]), []).append(a["task_id"])
        print(f"base passes per anchor: {{passes: tasks}} = {spread}", flush=True)
        print(f"anchors the base passed every time: {len(steady)} of {len(ledger['anchors'])}", flush=True)

    print(f"anchors from screening: {len(ledger['anchors'])} -> {sorted(done)}", flush=True)
    print(f"left out as never solved: {sorted(unsolvable)}", flush=True)
    n = 0
    for td in dirs:
        tid = td.name
        if tid in done or tid in ledger["runs"]:
            continue
        if args.limit and n >= args.limit:
            break
        job = {
            "task": (td / "task.md").read_text(encoding="utf-8").strip(),
            "task_id": tid,
            "domain": args.domain,
            "workspace": (td / "workspace").as_posix(),
            "mode": "parallel",
            "k": args.k,
            "timeout": args.timeout,
            "dsh_profile": PROFILE,
            "dsh_cli": DSH_CLI,
            "runs_root": runs_root.as_posix(),
            "verifier": graders[tid].as_posix(),
            "verify_timeout": 120,
            "verifier_hint": False,
            "anchors": anchors_path.as_posix(),
            "anchor_limit": 3,
            "anchor_min_passes": 1 + args.recheck,
        }
        job_path = work / "jobs" / f"{tid}.json"
        job_path.write_text(json.dumps(job, ensure_ascii=False, indent=2), encoding="utf-8")
        t0 = time.time()
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", "-m", "harness2_dsh.cli", "run", "--job", str(job_path)],
            cwd=str(REPO), env={**_clean_env(), "PYTHONPATH": str(REPO), "PYTHONUTF8": "1"},
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        (work / "logs" / f"{tid}.out").write_text(proc.stdout or "", encoding="utf-8")
        (work / "logs" / f"{tid}.err").write_text(proc.stderr or "", encoding="utf-8")
        parsed = _last_json(proc.stdout)
        verification = (parsed or {}).get("verification") or {}
        summary = (parsed or {}).get("summary") or {}
        sel = ((summary.get("selections") or {}).get("agg")) or {}
        base_ok = verification.get("base1", {}).get("passed")
        entry = {
            "wall_s": round(time.time() - t0, 1),
            "status": summary.get("status"),
            "base1": base_ok,
            "verification": verification,
            "chosen_label": sel.get("chosen_label"),
            "chosen_tree_is_base": sel.get("chosen_tree_is_base"),
            "why": sel.get("why"),
            "errors": summary.get("errors") or (parsed or {}).get("errors") or [],
        }
        if base_ok is True:
            ledger["anchors"].append(_anchor(td, graders[tid]))
            entry["became_anchor"] = True
        adopted = (sel.get("chosen_label") or "") if sel.get("chosen_tree_is_base") is False else ""
        if adopted and (runs_root / "runs").is_dir():
            src = next(runs_root.glob(f"runs/*/{tid}/harnesses/{adopted}"), None)
            if src is not None:
                dst = work / "adopted" / f"{tid}-{adopted}"
                shutil.rmtree(dst, ignore_errors=True)
                shutil.copytree(src, dst)
                entry["adopted_dir"] = str(dst)
        ledger["runs"][tid] = entry
        save()
        n += 1
        print(f"[{n}] {tid}: base1={base_ok} chosen={sel.get('chosen_label')} new_harness={bool(adopted)} "
              f"{entry['wall_s']}s | {str(sel.get('why'))[:150]}", flush=True)
    print(f"loop runs: {n}; anchors now: {len(ledger['anchors'])}; adopted harnesses: "
          f"{sorted(k for k, v in ledger['runs'].items() if v.get('adopted_dir'))}", flush=True)
    return 0


def _last_json(stdout: str) -> dict | None:
    for line in reversed((stdout or "").splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                return json.loads(line)
            except json.JSONDecodeError:
                continue
    return None


def _clean_env() -> dict:
    import os

    return {k: v for k, v in os.environ.items() if not k.upper().startswith(("PYTHON", "DSH_"))}


if __name__ == "__main__":
    raise SystemExit(main())
