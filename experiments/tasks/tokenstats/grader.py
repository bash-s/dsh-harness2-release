"""Hidden Unicode token-statistics tests for the local tokenstats task."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASES = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))


def grade(workspace: Path) -> dict:
    checks: list[dict] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    ws = Path(workspace)
    script = ws / "tokenstats.py"
    check("tokenstats.py exists", script.is_file())

    harness_names = {"SPEC.md", "tokenstats.py", "AGENTS.md", "TASK.md"}
    extra = []
    for p in ws.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(ws).as_posix()
        if rel in harness_names or rel.startswith(".agents/") or rel.startswith("scripts/"):
            continue
        extra.append(rel)
    extra.sort()
    check("workspace has no extra agent-produced files", not extra, f"extra: {extra[:20]}")

    if not script.is_file():
        return {"passed": False, "checks": len(checks), "failed": ["tokenstats.py exists"],
                "details": checks}

    for case in CASES:
        name = case["name"]
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            inp = td_path / "input.txt"
            outp = td_path / "output.json"
            inp.write_bytes(case["text"].encode("utf-8"))
            try:
                proc = subprocess.run(
                    [sys.executable, str(script), str(inp), str(outp)],
                    cwd=str(ws), capture_output=True, text=True, timeout=60,
                )
            except Exception as exc:
                check(name, False, f"run error: {type(exc).__name__}: {exc}")
                continue
            if proc.returncode != 0:
                check(name, False, f"exit {proc.returncode}: {proc.stderr[-500:]}")
                continue
            try:
                got = json.loads(outp.read_text(encoding="utf-8"))
            except Exception as exc:
                check(name, False, f"output not JSON: {exc}")
                continue
            good = got == case["expected"]
            detail = "" if good else f"got {json.dumps(got, ensure_ascii=False)[:800]}"
            check(name, good, detail)

    failed = [c["name"] for c in checks if not c["ok"]]
    return {"passed": not failed, "checks": len(checks), "failed": failed, "details": checks}
