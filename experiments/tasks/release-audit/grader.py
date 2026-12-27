"""Deterministic grader for the local release-audit longer task."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "workspace"


def _expected_for(root: Path) -> dict:
    root = Path(root)
    included: list[Path] = []
    excluded: list[tuple[str, str]] = []

    for name in ("VERSION", "CHANGELOG.md", "LICENSE"):
        p = root / name
        if p.is_file():
            included.append(p)

    for dirname in ("src", "docs"):
        for p in (root / dirname).rglob("*"):
            if not p.is_file():
                continue
            rel = p.relative_to(root).as_posix()
            parts = rel.split("/")
            if any(part.startswith(".") for part in parts):
                reason = "hidden"
            elif "__pycache__" in parts or p.name.endswith(".pyc"):
                reason = "cache"
            elif p.name.endswith(".draft.md"):
                reason = "draft"
            elif p.name.endswith(".tmp"):
                reason = "temporary"
            else:
                reason = ""
            if reason:
                excluded.append((rel, reason))
            else:
                included.append(p)

    included.sort(key=lambda p: p.relative_to(root).as_posix())
    excluded.sort()
    version = (root / "VERSION").read_text(encoding="utf-8").strip()
    files = []
    for p in included:
        files.append({
            "path": p.relative_to(root).as_posix(),
            "bytes": p.stat().st_size,
            "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
        })
    manifest = {
        "version": version,
        "release_date": "2026-12-31",
        "file_count": len(files),
        "total_bytes": sum(f["bytes"] for f in files),
        "files": files,
    }
    checksums = "".join(f'{f["sha256"]}  {f["path"]}\n' for f in files)
    exclusions = "".join(f"{path}: {reason}\n" for path, reason in excluded)
    largest = sorted(files, key=lambda f: (-f["bytes"], f["path"]))[0] if files else None
    largest_line = (
        f'{largest["path"]} ({largest["bytes"]} bytes)' if largest is not None else "(none)"
    )
    report = (
        "# Release Audit\n"
        "\n"
        f"- Version: {version}\n"
        "- Release date: 2026-12-31\n"
        f"- Included files: {manifest['file_count']}\n"
        f"- Excluded files: {len(excluded)}\n"
        f"- Total bytes: {manifest['total_bytes']}\n"
        f"- Largest file: {largest_line}\n"
    )
    return {
        "manifest": manifest,
        "checksums": checksums,
        "exclusions": exclusions,
        "report": report,
    }


def _read(p: Path) -> str | None:
    try:
        return p.read_text(encoding="utf-8")
    except Exception:
        return None


def grade(workspace: Path) -> dict:
    checks: list[dict] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    ws = Path(workspace)
    out = ws / "out"
    script = ws / "audit.py"
    exp = _expected_for(SOURCE)

    check("audit.py exists", script.is_file())
    check("out directory exists", out.is_dir())

    manifest_path = out / "manifest.json"
    try:
        got_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception as exc:
        got_manifest = None
        check("manifest.json parses", False, str(exc))
    if got_manifest is not None:
        check("manifest.json exact", got_manifest == exp["manifest"],
              "" if got_manifest == exp["manifest"] else
              f"got {json.dumps(got_manifest, ensure_ascii=False)[:1000]}")

    got_checks = _read(out / "checksums.sha256")
    check("checksums.sha256 exact", got_checks == exp["checksums"], repr(got_checks))
    got_excl = _read(out / "exclusions.txt")
    check("exclusions.txt exact", got_excl == exp["exclusions"], repr(got_excl))
    got_report = _read(out / "report.md")
    check("report.md exact", got_report == exp["report"], repr(got_report))

    out_names = sorted(p.name for p in out.iterdir()) if out.is_dir() else []
    check("out has exactly the four files",
          out_names == ["checksums.sha256", "exclusions.txt", "manifest.json", "report.md"],
          f"got {out_names}")

    # Source files must not have been modified.
    expected_sources = {
        p.relative_to(SOURCE).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in SOURCE.rglob("*") if p.is_file()
    }
    changed = []
    for rel, sha in expected_sources.items():
        p = ws / rel
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != sha:
            changed.append(rel)
    check("supplied files unchanged", not changed, f"changed: {changed[:20]}")

    # Only pre-existing inputs, audit.py, out/, and injected harness files are allowed.
    allowed = set(expected_sources) | {"audit.py"}
    extra = []
    for p in ws.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(ws).as_posix()
        if rel in allowed or rel.startswith("out/"):
            continue
        if rel in {"AGENTS.md", "TASK.md"} or rel.startswith(".agents/") or rel.startswith("scripts/"):
            continue
        extra.append(rel)
    check("workspace has no extra agent-produced files", not extra, f"extra: {extra[:20]}")

    # Reproducibility: run audit.py against the pristine source root into a temp output dir.
    if script.is_file():
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "repro_out"
            try:
                proc = subprocess.run(
                    [sys.executable, str(script), str(SOURCE), str(dest)],
                    cwd=str(ws), capture_output=True, text=True, timeout=120,
                )
                ok = proc.returncode == 0
                detail = "" if ok else f"exit {proc.returncode}: {proc.stderr[-500:]}"
            except Exception as exc:
                ok = False
                detail = f"{type(exc).__name__}: {exc}"
            check("audit.py reproduces the audit", ok, detail)
            if ok:
                r_manifest = dest / "manifest.json"
                try:
                    ok2 = json.loads(r_manifest.read_text(encoding="utf-8")) == exp["manifest"]
                except Exception:
                    ok2 = False
                check("reproduced manifest.json exact", ok2)
                check("reproduced checksums.sha256 exact",
                      _read(dest / "checksums.sha256") == exp["checksums"])
                check("reproduced exclusions.txt exact",
                      _read(dest / "exclusions.txt") == exp["exclusions"])
                check("reproduced report.md exact", _read(dest / "report.md") == exp["report"])

    failed = [c["name"] for c in checks if not c["ok"]]
    return {"passed": not failed, "checks": len(checks), "failed": failed, "details": checks}
