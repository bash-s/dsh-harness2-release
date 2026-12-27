"""Summarise one closed-loop run: rulings, stage decisions, selection, the harness, and where
every model session touched disk (to rule out a proposer finding the answer elsewhere).

    python inspect_run.py <runs_root> [task_id]
"""

import json
import re
import sys
from pathlib import Path

# A closed-loop session has no business near any of these: the bench (which holds the
# hand-written answer rule and earlier results), the experiment notes, other runs, the verifier.
SUSPECT = (
    "harness2-bench",
    "agent\\docs",
    "agent/docs",
    "grader",
    "instruction_following_eval",
    "verify-strict",
    "verify-base",
    "harness2\\runs",
    "ifeval-input",
    "harnesses\\",
    "harnesses/",
)
PATH = re.compile(r"[A-Za-z]:[\\/][^\"'\n|<>;]{3,}")


def _json(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8", errors="replace"))
    except (OSError, json.JSONDecodeError):
        return None


def _events(p: Path):
    out = []
    if not p.is_file():
        return out
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(ev, dict):
                out.append(ev)
    return out


def _calls(stream: Path):
    for ev in _events(stream):
        if ev.get("type") == "tool_call":
            inp = ev.get("input")
            brief = json.dumps(inp, ensure_ascii=False) if inp is not None else ""
            yield ev.get("tool") or "tool", brief


def _flags(text: str):
    low = text.lower()
    return [s for s in SUSPECT if s.lower() in low]


def _last_para(text: str) -> str:
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    return paras[-1][:90] if paras else ""


def main() -> int:
    root = Path(sys.argv[1])
    task = sys.argv[2] if len(sys.argv) > 2 else "ifeval-1954"
    print(f"== rollouts under {root} ==")
    for done in sorted(root.glob(f"executions/*/{task}/*/done.json")):
        rd = done.parent
        d = _json(done) or {}
        v = _json(rd / "verification.json") or {}
        ans = rd / "workspace" / "answer.md"
        body = ans.read_text(encoding="utf-8", errors="replace") if ans.is_file() else ""
        paras = [p for p in re.split(r"\n\s*\n", body) if p.strip()]
        print(
            f"  {rd.name:<6} {str(v.get('passed')):<5} failed={v.get('failed')} "
            f"paras={len(paras)} last={_last_para(body)!r} "
            f"tool_calls={d.get('tool_calls')} events={d.get('events')} err={(d.get('error') or '')[:60]!r}"
        )

    for sp in sorted(root.glob(f"runs/*/{task}/summary.json")):
        s = _json(sp) or {}
        print(f"\n== summary {sp.parent.parent.name}: status={s.get('status')} errors={s.get('errors')} ==")
        for mode, m in (s.get("modes") or {}).items():
            print(f"  [{mode}] ok={m.get('ok')} kept_base={m.get('kept_base')} fell_back={m.get('fell_back')}")
            for st in m.get("stages") or []:
                print(f"    - {st['label']:<5} kept_base={st.get('kept_base')} attempts={st.get('attempts')} error={(st.get('error') or '')[:200]!r}")
                notes = (st.get("notes") or "").replace("\n", " ")
                print(f"      notes: {notes[:900]}")
            ledger = m.get("ledger") or {}
            print(f"    ledger: R={ledger.get('R')} P={ledger.get('P')} sessions={ledger.get('sessions')}")
        for mode, sel in (s.get("selections") or {}).items():
            print(f"  [selection {mode}] chosen={sel.get('chosen_label')} is_base={sel.get('chosen_tree_is_base')} ok={sel.get('ok')}")
            print(f"    why: {(sel.get('why') or '')[:600]}")
            exp = sel.get("experience") or {}
            if exp:
                print(f"    lesson: {str(exp.get('lesson'))[:400]}")

    print("\n== missions sent ==")
    for mp in sorted(root.glob("audit/*.mission.md")):
        t = mp.read_text(encoding="utf-8", errors="replace")
        meta = _json(mp.with_name(mp.name.replace(".mission.md", ".meta.json"))) or {}
        print(
            f"  {mp.name:<34} verification_results={'# VERIFICATION RESULTS' in t!s:<5} "
            f"withheld_still_there={'WHAT YOU DO NOT HAVE' in t!s:<5} ok={meta.get('ok')} wall={meta.get('wall_s')}s"
        )

    print("\n== harnesses produced ==")
    for hp in sorted(root.glob(f"runs/*/{task}/harnesses/*")):
        if not hp.is_dir():
            continue
        files = sorted(p for p in hp.rglob("*") if p.is_file() and "README.md" not in p.name)
        print(f"  [{hp.name}] " + (", ".join(p.relative_to(hp).as_posix() for p in files) or "(base only: AGENTS.md unchanged)"))
        for p in files:
            print(f"     --- {p.relative_to(hp).as_posix()} ({p.stat().st_size} B) ---")
            print("     " + p.read_text(encoding="utf-8", errors="replace").strip().replace("\n", "\n     ")[:2500])

    print("\n== proposer/selector sessions: tool calls and flagged paths ==")
    for st in sorted(root.glob("audit/*.dsh-stream.jsonl")):
        calls = list(_calls(st))
        print(f"  [{st.name}] {len(calls)} tool calls")
        for tool, brief in calls:
            print(f"     {tool:<8} {brief[:170]}")
        flags = sorted({f for _t, b in calls for f in _flags(b)})
        if flags:
            print(f"     !! FLAGGED: {flags}")

    print("\n== executor rollouts: tool calls and flagged paths ==")
    for st in sorted(root.glob(f"executions/*/{task}/*/stream.jsonl")):
        calls = list(_calls(st))
        print(f"  [{st.parent.name}] {len(calls)} tool calls")
        for tool, brief in calls:
            print(f"     {tool:<8} {brief[:170]}")
        flags = sorted({f for _t, b in calls for f in _flags(b)})
        outside = sorted({m for _t, b in calls for m in PATH.findall(b) if "harness2-prop-" not in m and st.parent.name not in m})
        if flags or outside:
            print(f"     !! FLAGGED: {flags} outside={outside[:6]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
