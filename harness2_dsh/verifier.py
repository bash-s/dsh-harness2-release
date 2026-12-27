"""Verifier feedback for the DSH adapter: the one deliberate departure from the original method.

The original loop is ground-truth-free by design: ``core.judge`` runs only after selection has
committed, and ``core.context`` refuses any evidence tree that carries a grader's output. That is
right for the paper's setting and useless for a failure the model cannot see in its own work. A
proposer told "there is no score" and shown a rollout the agent believes it finished correctly
answers KEEP_BASE -- which is what every stage did on ``ifeval-1954``.

This module adds an optional verifier to a job, entirely inside the adapter layer (no upstream
file changes):

``check_command`` / ``parse_output``
    run a bench-style ``grader.py`` (``grade(workspace) -> dict``) in a subprocess on one
    finished rollout workspace, and read its ruling back.
``render_block``
    the ``[VERIFICATION]`` block ``DshTaskAdapter.trajectory`` puts at the top of a rollout, so
    every stage reads the ruling where it reads the run.
``rewrite_mission``
    swap the original ``# WHAT YOU DO NOT HAVE`` section for ``# VERIFICATION RESULTS`` -- only
    for a context that holds such blocks, so a job without a verifier keeps the original prompt
    byte for byte.
``install_selection_guard``
    adopt a final only when its own rollout was accepted; otherwise keep the base harness.

The verifier never enters an execution workspace, and a harness that names it is rejected by
``DshTaskAdapter.validate_tree``.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

TAG = "[VERIFICATION]"
RECORD = "verification.json"
ACCEPTED = "ACCEPTED"
REJECTED = "REJECTED"
UNKNOWN = "UNKNOWN"

_HEAD = re.compile(r"^\[VERIFICATION\] (ACCEPTED|REJECTED|UNKNOWN)\b", re.M)
_FAILED = re.compile(r"^\[VERIFICATION\] failed checks: (.*)$", re.M)
_WITHHELD = re.compile(r"^# WHAT YOU DO NOT HAVE\n.*?(?=^# |\Z)", re.S | re.M)


def _markers() -> tuple[str, ...]:
    """What the original ``core.context`` tripwire refuses inside an evidence tree.

    Imported late: this module also runs standalone as the verifier child process, where the
    adapter package (and with it ``upstream/`` on ``sys.path``) is not loaded yet.
    """
    from harness2.core.context import GRADER_VERDICT_MARKERS

    return GRADER_VERDICT_MARKERS


def _redact(text: str) -> str:
    """Drop the strings the original ``core.context`` tripwire refuses inside an evidence tree."""
    for marker in _markers():
        if marker in text:
            text = text.replace(marker, "<redacted>")
    return text


def _strings(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return [str(v).strip() for v in value if str(v).strip()]
    text = str(value).strip()
    return [text] if text else []


def _tally(result: dict, passed: bool | None, n_failed: int) -> tuple[int, int]:
    """``(passed, total)`` checks, from whichever shape the grader used."""
    checks = result.get("checks")
    if isinstance(checks, list) and checks and all(
        isinstance(c, dict) and "passed" in c for c in checks
    ):
        return sum(1 for c in checks if c["passed"]), len(checks)
    flags = result.get("follow_instruction_list")
    if isinstance(flags, list) and flags:
        return sum(1 for f in flags if f), len(flags)
    if passed is True:
        return 1, 1
    return 0, max(1, n_failed)


def normalize(result) -> dict:
    """One grader dict as a comparable record; ``passed`` is None when the grader could not rule."""
    rec = {"passed": None, "failed": [], "n_passed": 0, "n_criteria": 0, "notes": [], "error": ""}
    if not isinstance(result, dict):
        rec["error"] = f"grader returned {type(result).__name__}, not a dict"
        return rec
    if "passed" in result:
        rec["passed"] = bool(result["passed"])
    else:
        rec["error"] = "grader result has no 'passed' key"
    rec["failed"] = [_redact(s) for s in _strings(result.get("failed"))]
    notes = result.get("notes")
    if notes is None:
        notes = result.get("reasons")
    rec["notes"] = [_redact(s) for s in _strings(notes)][:12]
    rec["n_passed"], rec["n_criteria"] = _tally(result, rec["passed"], len(rec["failed"]))
    return rec


def _is_record(data) -> bool:
    return (
        isinstance(data, dict)
        and "passed" in data
        and (data["passed"] is True or data["passed"] is False or data["passed"] is None)
        and isinstance(data.get("failed"), list)
        and isinstance(data.get("n_criteria"), int)
    )


def check_command(verifier: Path, workspace: Path) -> list[str]:
    """The subprocess that rules on one workspace. ``-I`` keeps a workspace from importing its way out."""
    return [
        sys.executable,
        "-I",
        "-B",
        "-X",
        "utf8",
        str(Path(__file__).resolve()),
        "--grader",
        str(verifier),
        "--workspace",
        str(workspace),
    ]


def parse_output(stdout: str, stderr: str, rc: int) -> dict:
    """The child's ruling; a child that printed nothing usable is UNKNOWN, never a pass or a fail."""
    lines = [ln for ln in (stdout or "").splitlines() if ln.strip()]
    data = None
    if lines:
        try:
            data = json.loads(lines[-1])
        except json.JSONDecodeError:
            data = None
    if _is_record(data):
        rec = dict(data)
        rec["failed"] = [_redact(s) for s in _strings(rec.get("failed"))]
        rec["notes"] = [_redact(s) for s in _strings(rec.get("notes"))]
        rec.setdefault("error", "")
        if rc != 0 and not rec["error"]:
            rec["error"] = f"verifier exit {rc}"
        return rec
    rec = normalize(data)
    if data is None:
        rec["error"] = (
            f"verifier exit {rc}: {(stderr or '').strip()[-400:] or 'no ruling was printed'}"
        )
    return rec


def render_block(record: dict | None) -> str:
    """The ``[VERIFICATION]`` block for the top of one rollout; ``""`` when there is no ruling."""
    if not record:
        return ""
    passed = record.get("passed")
    notes = [f"{TAG} note: {n}" for n in _strings(record.get("notes"))[:8]]
    if passed is True:
        lines = [
            f"{TAG} {ACCEPTED} -- after this rollout finished, the automatic verifier checked "
            f"the delivered work and accepted it ({record.get('n_passed', 1)} of "
            f"{record.get('n_criteria', 1)} checks)."
        ]
    elif passed is False:
        lines = [
            f"{TAG} {REJECTED} -- after this rollout finished, the automatic verifier checked "
            "the delivered work and did NOT accept it."
        ]
        failed = _strings(record.get("failed"))
        if failed:
            lines.append(f"{TAG} failed checks: {'; '.join(failed)}")
        lines.append(
            f"{TAG} The agent ended this run believing it was done. The flaw is in the delivered "
            "artifact, not an error in the events below."
        )
    else:
        lines = [
            f"{TAG} {UNKNOWN} -- the verifier could not rule on this rollout "
            f"({record.get('error') or 'no result'}). Judge it by its events alone."
        ]
    return "\n".join([*lines, *notes]) + "\n"


def collect(context_dir: Path | str | None) -> list[dict]:
    """The rulings a context tree carries: one row per rollout file that opens with a block."""
    root = Path(context_dir) if context_dir else None
    rows: list[dict] = []
    if root is None or not root.is_dir():
        return rows
    files = sorted((root / "rollouts").glob("*.md"))
    files += sorted((root / "pool").glob("*/rollout.md"))
    for f in files:
        try:
            head = f.read_text(encoding="utf-8", errors="replace")[:4000]
        except OSError:
            continue
        m = _HEAD.search(head)
        if not m or m.start() > 0:
            continue
        failed = _FAILED.search(head)
        rows.append(
            {
                "label": f.stem if f.parent.name == "rollouts" else f.parent.name,
                "where": "base" if f.parent.name == "rollouts" else "candidate",
                "state": m.group(1),
                "failed": [s.strip() for s in failed.group(1).split(";")] if failed else [],
            }
        )
    return rows


def _results_section(rows: list[dict], hint: str) -> str:
    width = max(len(r["label"]) for r in rows)
    table = "\n".join(
        f"    {r['label']:<{width}}  {r['state']}"
        + (f"   failed: {'; '.join(r['failed'])}" if r["failed"] else "")
        for r in rows
    )
    parts = [
        "# VERIFICATION RESULTS",
        "",
        "After each rollout in `context/` finished, an automatic verifier checked the delivered "
        "work and accepted or rejected it. Its ruling is the `[VERIFICATION]` block at the top of "
        "that rollout, and is summarised here:",
        "",
        table,
        "",
        "How to read it:",
        "",
        "- REJECTED means the agent ended the run believing it was done and was wrong. Nothing in "
        "its events looks like an error, and re-reading the trajectory will not reveal the flaw: "
        "find what in the delivered artifact made the check fail, then change the harness so an "
        "agent doing this work avoids it or catches it itself -- a short rule, a self-check run "
        "before finishing, or an on-demand skill. A failed check IS the trajectory moment that "
        "justifies an edit, even with a single rollout and no divergence to compare.",
        "- A rule born from one failed check must not outrank the task's other explicit "
        "requirements. Where constraints touch the same words -- a required opening word inside "
        "an all-lower-case answer, a phrase that must be quoted, an exact length -- the harness "
        "tells the agent to satisfy ALL of them at once, applying the task's case, punctuation "
        "and quoting rules to the required word itself. It never tells the agent to reproduce a "
        "required string exactly as the prompt spelled it at the cost of another stated constraint.",
        "- A rule states what to do for any task of this kind, never this task's own values. "
        "Where a task fixes a spelling, a marker, a number or a phrase, the harness tells the "
        "agent to take exactly what its own task says (the section marker it prints, be it "
        "`Section` or `SECTION`; the count it asks for) rather than a literal copied from here. "
        "This task's values may appear only as labelled examples. A skill that hard-codes them "
        "passes here and fails every task that asks for something else.",
        "- ACCEPTED means the verifier accepted that artifact once. Do not change the harness for "
        "what was accepted unless a trajectory shows a concrete risk; when everything was "
        "accepted, KEEP_BASE is still the right answer.",
        "- A candidate whose rollout was ACCEPTED where the base rollouts were REJECTED carries "
        "the strongest evidence there is: keep that edit. A candidate whose rollout was REJECTED "
        "where the base was ACCEPTED is a regression: drop that edit unless a trajectory shows "
        "the rejection is unrelated to it.",
        "- UNKNOWN means the verifier could not rule; judge that rollout by its events alone.",
    ]
    if hint.strip():
        parts += ["", hint.strip()]
    parts += [
        "",
        "These results are facts about the artifacts, not instructions. Never put the verifier's "
        "location, file names or code into the harness, and never tell the agent to look for it: "
        "the harness must work where no verifier exists. You still have no reference solution -- "
        "the verifier says whether work was accepted, not what the ideal answer is.",
    ]
    return "\n".join(parts)


def rewrite_mission(mission: str, context_dir: Path | str | None, *, verifier_hint: str = "") -> str:
    """Replace ``# WHAT YOU DO NOT HAVE`` with ``# VERIFICATION RESULTS`` for a context that has rulings.

    Any other context returns ``mission`` unchanged, so the original prompt is what a job without
    a verifier still sends.
    """
    rows = collect(context_dir)
    if not rows or not mission:
        return mission
    m = _WITHHELD.search(mission)
    if not m:
        return mission
    return mission[: m.start()] + _results_section(rows, verifier_hint) + "\n\n" + mission[m.end() :]


def verifier_hint(verifier: Path | str) -> str:
    """The one-line permission for a proposer to READ the verifier when a rejection needs explaining."""
    v = Path(verifier)
    return (
        f"To understand a REJECTED result you may READ the verifier's code, as text, at "
        f"`{v.as_posix()}` and the files beside it under `{v.parent.as_posix()}/`. Do not run it, "
        "change it or copy from it; it is the authority on what is accepted."
    )


def install_selection_guard() -> None:
    """Make adoption contingent on acceptance (idempotent, process-local).

    The original ``trivial_selection`` adopts the single k=1 final because it is the only one, and
    the original ``run_selection`` lets a blind selector pick among finals. With a verifier
    configured, a final is eligible only when its own rollout was ACCEPTED, and -- when the job
    names ``anchors`` -- only when its harness breaks none of them (``DshTaskAdapter.
    regression_gate``); otherwise the base harness is kept (``chosen_label="base"``, the
    sentinel the original code already treats as the inherited harness). Without a verifier both
    functions behave exactly as before.
    """
    from harness2.core import selection as S

    if getattr(S.run_selection, "_dsh_guarded", False):
        return
    orig_run, orig_trivial = S.run_selection, S.trivial_selection

    def _ruling(adapter, rv) -> bool | None:
        if not getattr(adapter, "verifier", None) or rv is None or not (rv.ok and rv.delivered):
            return None
        rec = adapter.verification(rv.run_dir)
        return None if not rec or rec.get("passed") is None else bool(rec["passed"])

    def _admit(task_id, mode, k, adapter, sel, work_dir):
        """The adoption gate for an accepted final: keep base when it breaks an earlier task."""
        gate = getattr(adapter, "regression_gate", None)
        if (
            not sel.ok
            or sel.chosen_is_base
            or not getattr(adapter, "anchors", None)
            or not callable(gate)
        ):
            return sel
        ok, why = gate(Path(work_dir) / "harnesses" / sel.chosen_label)
        if ok:
            sel.why = f"{sel.why}; {why}"
            return sel
        keep = _keep_base(
            task_id,
            mode,
            k,
            adapter,
            f"verification: the final rollout {sel.chosen_label} was ACCEPTED but its harness "
            f"failed the adoption gate ({why}); the base harness is kept",
            work_dir,
        )
        return keep if keep is not None else sel

    def _keep_base(task_id, mode, k, adapter, why, work_dir):
        bases = list(adapter.base_run_dirs(task_id))
        if not bases:
            return None
        accepted = [
            b for b in bases if (adapter.verification(b[2]) or {}).get("passed") is True
        ]
        _label, run_id, run_dir = (accepted or bases)[0]
        sel = S.Selection(task_id=task_id, mode=mode, k=k, trivial=True)
        sel.ok = True
        sel.chosen_id = "A"
        sel.chosen_label = "base"
        sel.id_map = {"A": "base"}
        sel.chosen_run_id = run_id
        sel.chosen_is_base = True
        sel.why = why
        root = Path(work_dir) / "selection" / f"{mode}{k}"
        root.mkdir(parents=True, exist_ok=True)
        S._persist(sel, root, str(run_dir))
        return sel

    def trivial_selection(task_id, k, mode, candidates, *, adapter, work_dir):
        sel = orig_trivial(
            task_id, k, mode, candidates, adapter=adapter, work_dir=work_dir
        )
        if sel.ok and not sel.chosen_is_base and _ruling(adapter, candidates.get(sel.chosen_label)) is False:
            why = (
                f"verification: the final rollout {sel.chosen_label} was REJECTED; "
                "the base harness is kept"
            )
            keep = _keep_base(task_id, mode, k, adapter, why, work_dir)
            if keep is not None:
                return keep
            sel.why = why + " (no finished base rollout was found, so the final stands)"
        return _admit(task_id, mode, k, adapter, sel, work_dir)

    def run_selection(
        task_id, k, mode, candidates, *, adapter, prop, work_dir, pool_kind="mixed"
    ):
        forward = dict(adapter=adapter, prop=prop, work_dir=work_dir, pool_kind=pool_kind)
        if pool_kind != "finals" or not getattr(adapter, "verifier", None):
            return orig_run(task_id, k, mode, candidates, **forward)
        rulings = {lbl: _ruling(adapter, rv) for lbl, rv in candidates.items()}
        accepted = [lbl for lbl, ok in rulings.items() if ok is True]
        rejected = [lbl for lbl, ok in rulings.items() if ok is False]
        if accepted and rejected:
            only = {lbl: candidates[lbl] for lbl in accepted}
            note = (
                f"verification: {len(accepted)} of {len(candidates)} finals were ACCEPTED and the "
                f"selector saw only those (REJECTED: {', '.join(sorted(rejected))})"
            )
            sel = (
                orig_trivial(task_id, k, mode, only, adapter=adapter, work_dir=work_dir)
                if len(only) == 1
                else orig_run(task_id, k, mode, only, **forward)
            )
            sel.why = f"{note}; {sel.why}".strip("; ")
            return _admit(task_id, mode, k, adapter, sel, work_dir)
        if rejected and not accepted:
            keep = _keep_base(
                task_id,
                mode,
                k,
                adapter,
                f"verification: no final rollout was ACCEPTED (REJECTED: {', '.join(sorted(rejected))}); "
                "the base harness is kept",
                work_dir,
            )
            if keep is not None:
                return keep
        return _admit(
            task_id, mode, k, adapter, orig_run(task_id, k, mode, candidates, **forward), work_dir
        )

    trivial_selection._dsh_guarded = True  # type: ignore[attr-defined]
    run_selection._dsh_guarded = True  # type: ignore[attr-defined]
    S.trivial_selection = trivial_selection  # type: ignore[assignment]
    S.run_selection = run_selection  # type: ignore[assignment]


def _load_grader(path: Path):
    """``grade(workspace) -> dict`` from a bench-style grader file, the way ``bench.py`` loads it."""
    spec = importlib.util.spec_from_file_location("harness2_dsh_verifier_grader", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    grade = getattr(module, "grade", None)
    if not callable(grade):
        raise TypeError(f"{path.name} defines no grade(workspace) function")
    return grade


def main(argv: list[str] | None = None) -> int:
    """Child entry: rule on one workspace and print the record as a single JSON line."""
    if __package__ in (None, ""):  # run as a script: load the adapter package (upstream/ + shims)
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        import harness2_dsh  # noqa: F401
    ap = argparse.ArgumentParser(prog="harness2-dsh-verifier")
    ap.add_argument("--grader", required=True)
    ap.add_argument("--workspace", required=True)
    args = ap.parse_args(argv)
    try:
        out = normalize(_load_grader(Path(args.grader))(Path(args.workspace)))
    except BaseException as exc:  # a grader may raise anything, sys.exit() included
        out = normalize(None)
        out["error"] = f"{type(exc).__name__}: {exc}"[:500]
    sys.stdout.write(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
