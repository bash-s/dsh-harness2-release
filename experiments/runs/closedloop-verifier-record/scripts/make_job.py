"""Write one harness2_dsh job for the closed-loop experiment.

    python make_job.py <label> <hint 0|1> [k] [task_id]

The job lives under the staging root with the verifier copy, never next to harness2-bench (which
holds the hand-written answer rule and earlier results a proposer must not find). The task's
grader and meta are staged on demand; the IFEval checker library must already be staged once.
"""

import json
import shutil
import sys
from pathlib import Path

STAGE = Path(__file__).resolve().parent.parent  # the script sits in <stage>/scripts/
BENCH = Path(r"E:\agent\harness2-bench")

# The adapter's default before commit 8bd5b18 added the verification rules: the base that
# failed ifeval-1954 0/4.
OLD_BASE = (
    "Work carefully in the workspace. Read TASK.md first, carry out the task, "
    "produce the requested deliverables, and finish with the final answer.\n"
)


def main() -> int:
    label, hint = sys.argv[1], sys.argv[2] == "1"
    k = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    task_id = sys.argv[4] if len(sys.argv) > 4 else "ifeval-1954"
    task = BENCH / "tasks" / task_id
    staged = STAGE / "verifier" / "tasks" / task_id
    staged.mkdir(parents=True, exist_ok=True)
    for name in ("grader.py", "meta.json"):
        if not (staged / name).is_file():
            shutil.copy2(task / name, staged / name)
    job = {
        "task": (task / "task.md").read_text(encoding="utf-8").strip(),
        "task_id": task_id,
        "domain": f"{task_id}-closedloop-{label}",
        "workspace": (task / "workspace").as_posix() if (task / "workspace").is_dir() else "",
        "mode": "parallel",
        "k": k,
        "timeout": 300,
        "dsh_profile": "harness2",
        "dsh_cli": r"D:\dsh\resources\runtime\cli\bin\dsh.cmd",
        "runs_root": (STAGE / "runs" / label).as_posix(),
        "base_agents": OLD_BASE,
        "verifier": (staged / "grader.py").as_posix(),
        "verify_timeout": 120,
        "verifier_hint": hint,
    }
    if not job["workspace"]:
        del job["workspace"]
    out = STAGE / "jobs" / f"{label}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(job, ensure_ascii=False, indent=2), encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
