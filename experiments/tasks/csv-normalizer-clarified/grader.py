"""Hidden tests for the local csv-normalizer task."""
from __future__ import annotations

import csv
import json
import subprocess
from decimal import Decimal
import sys
import tempfile
from pathlib import Path

CASES = [
    {
        "name": "mixed invalid/duplicate/rounding",
        "rows": [
            ["AB-100", "  Alice   Smith ", " Alice@Example.COM ", " 7.005 ", " Red; blue;red ; "],
            ["cd-200", "Bob", "bob@example.com", "2", "x"],
            ["AB-300", "Carol", "carol@example.com", "bad", "y"],
            ["AB-100", "Alice Smith", "alice@example.com", "8.0", "green"],
            ["ZZ-999", "Dave", "dave@example.org", "1.005", "alpha;beta"],
        ],
        "expected": {
            "records": [
                {"id": "AB-100", "name": "Alice Smith", "email": "alice@example.com",
                 "score": 8.0, "tags": "green"},
                {"id": "ZZ-999", "name": "Dave", "email": "dave@example.org",
                 "score": 1.01, "tags": "alpha|beta"},
            ],
            "skipped_invalid": 2,
            "dropped_duplicates": 1,
        },
    },
    {
        "name": "tie keeps later row",
        "rows": [
            ["AC-100", "First", "first@example.com", "5", "a"],
            ["AC-100", "Second", "second@example.com", "5.000", "b"],
        ],
        "expected": {
            "records": [
                {"id": "AC-100", "name": "Second", "email": "second@example.com",
                 "score": 5.0, "tags": "b"},
            ],
            "skipped_invalid": 0,
            "dropped_duplicates": 1,
        },
    },
    {
        "name": "validation edges, tabs, negative rounding, tags",
        "rows": [
            ["AA-000", "", "a@b.co", "1", "x"],
            ["AA-001", "Val", "not-an-email", "1", "x"],
            ["AA-002", "Val", "val@example", "1", "x"],
            ["AA-003", "Val", "val@example.com", "NaN", "x"],
            ["AA-004", "Val", "val@example.com", "Infinity", "x"],
            ["AA-005", "Val", "val@example.com", "  -1.005  ", ""],
            ["AA-006", "  Multi\t space", "  V@Example.COM", " .5 ", "A ; b ; ;a"],
        ],
        "expected": {
            "records": [
                {"id": "AA-005", "name": "Val", "email": "val@example.com",
                 "score": -1.01, "tags": ""},
                {"id": "AA-006", "name": "Multi space", "email": "v@example.com",
                 "score": 0.5, "tags": "a|b"},
            ],
            "skipped_invalid": 5,
            "dropped_duplicates": 0,
        },
    },
    {
        "name": "invalid rows do not take part in duplicate resolution",
        "rows": [
            ["AB-010", "First", "first@example.com", "2", "x"],
            ["AB-010", "Second", "second@example.com", "oops", "y"],
            ["AB-010", "Third", "third@example.com", "4", "z"],
        ],
        "expected": {
            "records": [
                {"id": "AB-010", "name": "Third", "email": "third@example.com",
                 "score": 4.0, "tags": "z"},
            ],
            "skipped_invalid": 1,
            "dropped_duplicates": 1,
        },
    },
    {
        "name": "empty valid result",
        "rows": [["AB-020", "Val", "valid@example.com", "notnum", "x"]],
        "expected": {"records": [], "skipped_invalid": 1, "dropped_duplicates": 0},
    },
    {
        "name": "quoted commas in fields",
        "rows": [["AB-030", "Doe, Jane", "jane@example.com", "3.1", "red;green"]],
        "expected": {
            "records": [
                {"id": "AB-030", "name": "Doe, Jane", "email": "jane@example.com",
                 "score": 3.1, "tags": "green|red"},
            ],
            "skipped_invalid": 0,
            "dropped_duplicates": 0,
        },
    },
]


RAW_CASES = [
    {
        "name": "blank lines before the header",
        "text": "\n\nid,name,email,score,tags\nAB-040,Alice,alice@example.com,1.0,x\n",
        "expected": {
            "records": [
                {"id": "AB-040", "name": "Alice", "email": "alice@example.com",
                 "score": 1.0, "tags": "x"},
            ],
            "skipped_invalid": 0,
            "dropped_duplicates": 0,
        },
    },
    {
        "name": "comma-only record is invalid, not a blank line",
        "text": "id,name,email,score,tags\n,,,,\nAB-041,Bob,bob@example.com,2,x\n",
        "expected": {
            "records": [
                {"id": "AB-041", "name": "Bob", "email": "bob@example.com",
                 "score": 2.0, "tags": "x"},
            ],
            "skipped_invalid": 1,
            "dropped_duplicates": 0,
        },
    },
    {
        "name": "scientific notation score is a finite decimal",
        "text": "id,name,email,score,tags\nAB-042,Carol,carol@example.com,1e3,x\n",
        "expected": {
            "records": [
                {"id": "AB-042", "name": "Carol", "email": "carol@example.com",
                 "score": 1000.0, "tags": "x"},
            ],
            "skipped_invalid": 0,
            "dropped_duplicates": 0,
        },
    },
]

HUGE_INPUT = (
    "id,name,email,score,tags\n"
    "AB-043,Dan,dan@example.com,123456789012345678901234567890.00,x\n"
)
HUGE_SCORE = Decimal("123456789012345678901234567890.00")


def _run(script: Path, ws: Path, text: str):
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        inp = td_path / "input.csv"
        outp = td_path / "output.json"
        with inp.open("w", encoding="utf-8", newline="") as f:
            f.write(text)
        try:
            proc = subprocess.run(
                [sys.executable, str(script), str(inp), str(outp)],
                cwd=str(ws), capture_output=True, text=True, timeout=60,
            )
        except Exception as exc:
            return None, f"run error: {type(exc).__name__}: {exc}"
        if proc.returncode != 0:
            return None, f"exit {proc.returncode}: {proc.stderr[-500:]}"
        try:
            raw = outp.read_text(encoding="utf-8")
            return raw, ""
        except Exception as exc:
            return None, f"output not readable: {exc}"


def grade(workspace: Path) -> dict:
    checks: list[dict] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    ws = Path(workspace)
    script = ws / "normalize.py"
    check("normalize.py exists", script.is_file())
    # The adapter/harness always injects AGENTS.md + TASK.md and may add
    # .agents/skills or scripts.  Only agent-produced extra files are violations.
    harness_names = {"SPEC.md", "normalize.py", "AGENTS.md", "TASK.md"}
    extra = []
    for p in ws.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(ws).as_posix()
        if rel in harness_names or rel.startswith(".agents/") or rel.startswith("scripts/"):
            continue
        extra.append(rel)
    extra.sort()
    check("workspace has no extra agent-produced files", not extra, f"extra: {extra}")

    if not script.is_file():
        return {"passed": False, "checks": len(checks), "failed": ["normalize.py exists"], "details": checks}

    for case in CASES:
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            inp = td_path / "input.csv"
            outp = td_path / "output.json"
            with inp.open("w", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                w.writerow(["id", "name", "email", "score", "tags"])
                w.writerows(case["rows"])
            try:
                proc = subprocess.run(
                    [sys.executable, str(script), str(inp), str(outp)],
                    cwd=str(ws), capture_output=True, text=True, timeout=60,
                )
            except Exception as exc:
                check(case["name"], False, f"run error: {type(exc).__name__}: {exc}")
                continue
            if proc.returncode != 0:
                check(case["name"], False, f"exit {proc.returncode}: {proc.stderr[-500:]}")
                continue
            try:
                got = json.loads(outp.read_text(encoding="utf-8"))
            except Exception as exc:
                check(case["name"], False, f"output not JSON: {exc}")
                continue
            good = got == case["expected"]
            detail = "" if good else f"got {json.dumps(got, ensure_ascii=False)[:800]}"
            check(case["name"], good, detail)

    for case in RAW_CASES:
        raw, err = _run(script, ws, case["text"])
        if raw is None:
            check(case["name"], False, err)
            continue
        try:
            got = json.loads(raw)
        except Exception as exc:
            check(case["name"], False, f"output not JSON: {exc}")
            continue
        good = got == case["expected"]
        detail = "" if good else f"got {json.dumps(got, ensure_ascii=False)[:800]}"
        check(case["name"], good, detail)

    raw, err = _run(script, ws, HUGE_INPUT)
    if raw is None:
        check("large finite decimal accepted without crashing", False, err)
    else:
        try:
            got = json.loads(raw, parse_float=Decimal, parse_int=Decimal)
            recs = got.get("records") if isinstance(got, dict) else None
            good = (
                isinstance(recs, list) and len(recs) == 1
                and recs[0].get("score") == HUGE_SCORE
                and got.get("skipped_invalid") == 0
                and got.get("dropped_duplicates") == 0
            )
        except Exception as exc:
            good = False
        check("large finite decimal accepted without crashing", good)

    failed = [c["name"] for c in checks if not c["ok"]]
    return {"passed": not failed, "checks": len(checks), "failed": failed, "details": checks}
