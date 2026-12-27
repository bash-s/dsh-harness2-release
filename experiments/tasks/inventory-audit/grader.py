"""Deterministic grader for the local inventory-audit task."""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPECTED = json.loads((HERE / "expected.json").read_text(encoding="utf-8"))
RESTOCK = "SKU-102: 0\nSKU-104: 5\nSKU-105: 0\n"
AUDIT = "items=7;value=3634\n"


def grade(workspace: Path) -> dict:
    checks: list[dict] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    out = Path(workspace) / "out"
    report_path = out / "stock_report.json"
    report = None
    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
    except Exception as exc:
        check("stock_report.json parses as JSON", False, f"{type(exc).__name__}: {exc}")

    if report is not None:
        check(
            "stock_report top-level keys exact",
            set(report) == set(EXPECTED),
            f"got {sorted(report)}" if isinstance(report, dict) else "not an object",
        )
        check("generated_by matches", report.get("generated_by") == EXPECTED["generated_by"])
        for key in ("item_count", "total_value_cents", "low_skus", "overstock_skus", "inactive_skus"):
            check(f"{key} matches", report.get(key) == EXPECTED[key],
                  f"got {report.get(key)!r}")
        rows = report.get("rows")
        check("rows match exactly and in order", rows == EXPECTED["rows"],
              f"got {json.dumps(rows, ensure_ascii=False)[:500]}")
        if isinstance(rows, list):
            row_keys_ok = all(isinstance(r, dict) and set(r) == {"sku", "adjusted_stock", "value_cents", "status"} for r in rows)
            check("each row has exactly the required keys", row_keys_ok)

    try:
        restock = (out / "restock.md").read_text(encoding="utf-8")
    except Exception as exc:
        restock = None
        check("restock.md exists", False, str(exc))
    if restock is not None:
        check("restock.md exact text", restock == RESTOCK, repr(restock))

    try:
        audit = (out / "audit.txt").read_text(encoding="utf-8")
    except Exception as exc:
        audit = None
        check("audit.txt exists", False, str(exc))
    if audit is not None:
        check("audit.txt exact text", audit == AUDIT, repr(audit))

    failed = [c["name"] for c in checks if not c["ok"]]
    return {"passed": not failed, "checks": len(checks), "failed": failed, "details": checks}
