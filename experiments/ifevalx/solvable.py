#!/usr/bin/env python
"""Is each task satisfiable? Ask an agent that holds the official checker.

A task stays in a split only if some answer passes its grader. To tell the possible from the
merely hard, this runs the task under a solver harness: the agent gets ``scripts/check.py``,
which runs the official strict checker on ``answer.md`` and prints the number it measured for
every constraint, and is told to fix and re-check until all of them pass. Up to three fresh
attempts per task; one acceptance is a witness that the task can be done. The solver is this
pre-screen only -- no harness used for training or evaluation has ever seen the checker.

    python solvable.py --tasks "xtr-*" --work <dir>
    python solvable.py --tasks "xtr-*" --work <dir> --only <screen>/results.jsonl --attempts 3

``--only`` narrows the run to the tasks with a failing record in a screening's results file.
Verdicts are appended to ``<work>/solvable.jsonl``: task_id, attempt, passed, failed, run_dir.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

BENCH = Path(__file__).resolve().parent.parent
# Same conventions as run.py: the adaptation layer and the DSH CLI, overridable from the environment.
REPO = BENCH.parent / "dsh-harness2-upstream"  # replaced below by run.py's rule
for _cand in (os.environ.get("HARNESS2_DSH_ROOT"), BENCH.parent / "dsh-harness2-upstream", BENCH.parent):
    if _cand and (Path(_cand) / "harness2_dsh").is_dir():
        REPO = Path(_cand)
        break
DSH_CLI = os.environ.get("HARNESS2_DSH_CLI") or r"D:\dsh\resources\runtime\cli\bin\dsh.cmd"
if not Path(DSH_CLI).is_file():
    DSH_CLI = ""
PROFILE = os.environ.get("HARNESS2_DSH_PROFILE", "harness2")

if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

_lock = threading.Lock()

CHECKER = r'''"""Run the official strict checker on an answer for one task of this bench.

    python check.py <task_id> [answer.md]

One line per constraint -- PASS or FAIL, the constraint, the number the checker measured -- then
ALL PASS or NOT YET.
"""
import json
import re
import sys
from pathlib import Path

BENCH = Path("__BENCH__")  # the checker is copied into a rollout workspace; the bench stays put
sys.path.insert(0, str(BENCH))

from instruction_following_eval import evaluation_lib as EL  # noqa: E402
from instruction_following_eval import instructions_util as IU  # noqa: E402
import langdetect  # noqa: E402

langdetect.DetectorFactory.seed = 0


def measure(iid, kw, text):
    """What the checker counted, in the checker's own terms."""
    low = text.lower()
    if iid == "keywords:existence":
        return "found " + ", ".join(f"{k} x{len(re.findall(re.escape(k), text, flags=re.I))}" for k in kw["keywords"])
    if iid == "keywords:frequency":
        return f"found {len(re.findall(re.escape(kw['keyword']), text, flags=re.I))}"
    if iid == "keywords:forbidden_words":
        hit = [w for w in kw["forbidden_words"] if re.search(r"\b" + re.escape(w) + r"\b", text, flags=re.I)]
        return f"found {hit}" if hit else "found none"
    if iid == "keywords:letter_frequency":
        return f"found {low.count(kw['letter'])}"
    if iid == "length_constraints:number_words":
        return f"counted {IU.count_words(text)} words"
    if iid == "length_constraints:number_sentences":
        return f"counted {IU.count_sentences(text)} sentences"
    if iid == "length_constraints:number_paragraphs":
        return f"counted {len(re.split(r'\s?\*\*\*\s?', text))} pieces between *** dividers"
    if iid == "length_constraints:nth_paragraph_first_word":
        paras = [p.strip() for p in re.split(r"\n\n", text) if p.strip()]
        nth = kw["nth_paragraph"]
        start = paras[nth - 1].split()[0] if len(paras) >= nth and paras[nth - 1].split() else None
        return f"counted {len(paras)} paragraphs (blank-line separated); paragraph {nth} starts with {start!r}"
    if iid == "detectable_format:number_bullet_lists":
        n = len(re.findall(r"^\s*\*[^\*].*$", text, flags=re.M)) + len(re.findall(r"^\s*-.*$", text, flags=re.M))
        return f"counted {n} lines that start with * or -"
    if iid == "detectable_format:number_highlighted_sections":
        n = len(re.findall(r"\*[^\n\*]*\*", text)) + len(re.findall(r"\*\*[^\n\*]*\*\*", text))
        return f"counted about {n} *highlighted* spans"
    if iid == "detectable_format:multiple_sections":
        return f"counted {len(re.split(r'\s?' + kw['section_spliter'] + r'\s?\d+\s?', text)) - 1} section markers"
    if iid == "detectable_content:number_placeholders":
        return f"counted {len(re.findall(r'\[.*?\]', text))} bracketed placeholders"
    if iid == "detectable_content:postscript":
        pattern = r"\s*p\.\s?p\.\s?s.*$" if kw["postscript_marker"] == "P.P.S" else r"\s*p\.\s?s\..*$"
        return f"counted {len(re.findall(pattern, low, flags=re.M))} postscripts"
    if iid == "detectable_format:title":
        return f"found {re.findall(r'<<[^\n]+>>', text)}"
    if iid == "startend:end_checker":
        return f"the answer ends with {text.strip().strip(chr(34)).lower()[-48:]!r}"
    if iid == "startend:quotation":
        return f"first character {text.strip()[:1]!r}, last character {text.strip()[-1:]!r}"
    if iid == "change_case:english_capital":
        return f"isupper={text.isupper()} language={langdetect.detect(text)}"
    if iid == "change_case:english_lowercase":
        return f"islower={text.islower()} language={langdetect.detect(text)}"
    if iid == "change_case:capital_word_frequency":
        return f"counted {sum(1 for w in IU.nltk.word_tokenize(text) if w.isupper())} all-capital words"
    if iid == "punctuation:no_comma":
        return f"found {text.count(',')} commas"
    return ""


def main() -> int:
    task_id, answer = sys.argv[1], Path(sys.argv[2] if len(sys.argv) > 2 else "answer.md")
    meta = json.loads((BENCH / "tasks" / task_id / "meta.json").read_text(encoding="utf-8"))
    if not answer.is_file():
        print("FAIL answer.md does not exist in the workspace root")
        return 1
    response = answer.read_text(encoding="utf-8", errors="replace")
    inp = EL.InputExample(key=meta["key"], instruction_id_list=meta["instruction_id_list"],
                          prompt=meta["prompt"], kwargs=meta["kwargs"])
    strict = EL.test_instruction_following_strict(inp, {inp.prompt: response})
    for c, ok in zip(meta["constraints"], strict.follow_instruction_list):
        print(f"{'PASS' if ok else 'FAIL'} [{c['id']}] {c['text'].replace(chr(10), ' ')} -- {measure(c['id'], c['kwargs'], response)}")
    print("ALL PASS" if strict.follow_all_instructions else "NOT YET")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''

AGENTS = '''Solve the writing task in TASK.md so that every constraint in it holds at the same time.

The checker for this task is installed as `scripts/check.py`. Run it from the workspace root:

    & "{python}" scripts/check.py {task_id} answer.md

It prints one line per constraint: PASS or FAIL, the constraint, and the number the checker
measured. The last line is ALL PASS or NOT YET.

1. Read TASK.md and list every constraint before writing anything.
2. Write the complete response to `answer.md` in the workspace root. The file content is the
   response. Nothing else is read.
3. Run the checker. Fix every FAIL line and run it again; the measured number says how far off
   the answer is. Change the text, never the checker.
4. Stop when the last line reads ALL PASS, or after 25 rounds of fixing. Leave the best answer
   in `answer.md` either way.
5. Reply with the checker's last line and the list of constraints still failing, if any.
'''


def solver_dir(work: Path, task_id: str) -> Path:
    """A harness that knows the checker and the task's id."""
    d = work / "solver" / task_id
    (d / "scripts").mkdir(parents=True, exist_ok=True)
    (d / "scripts" / "check.py").write_text(CHECKER.replace("__BENCH__", BENCH.as_posix()), encoding="utf-8")
    (d / "AGENTS.md").write_text(AGENTS.format(python=sys.executable, task_id=task_id), encoding="utf-8")
    return d


def solve(task_dir: Path, attempt: int, work: Path, timeout: int) -> dict:
    """One solver session on one task; graded by the task's own grader; never raises."""
    from harness2_dsh.adapter import DshTaskAdapter

    task_id = task_dir.name
    run_id = f"{task_id}-solve{attempt}-{time.time_ns()}"
    record = {"task_id": task_id, "attempt": attempt, "run_id": run_id}
    t0 = time.time()
    try:
        adapter = DshTaskAdapter(
            runs_root=work / "runs",
            task_text=(task_dir / "task.md").read_text(encoding="utf-8").strip(),
            source_dir=task_dir / "workspace",
            task_id=task_id,
            domain="ifevalx-solvable",
            timeout=timeout,
            dsh_profile=PROFILE,
            dsh_cli=DSH_CLI,
            verifier=str(task_dir / "grader.py"),
            verify_timeout=180,
        )
        rd = adapter.execute(task_id, solver_dir(work, task_id), run_id)
        ruling = adapter.verification(rd)
        record.update(run_dir=str(rd), passed=ruling.get("passed"), failed=ruling.get("failed") or [],
                      error=ruling.get("error") or "")
    except Exception as exc:
        record.update(passed=None, failed=[], error=f"{type(exc).__name__}: {exc}"[:400])
    record["wall_s"] = round(time.time() - t0, 1)
    with _lock:
        with (work / "solvable.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        flag = {True: "PASS", False: "FAIL"}.get(record.get("passed"), "????")
        print(f"{flag} {task_id:<10} attempt {attempt} {record['wall_s']:>7.1f}s "
              f"{'; '.join(f.split(':')[0] for f in record['failed']) or record.get('error', '')[:90]}", flush=True)
    return record


def main() -> int:
    import fnmatch

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tasks", required=True, help="name glob under the bench tasks directory")
    ap.add_argument("--work", required=True, help="a staging directory away from the bench")
    ap.add_argument("--only", default="", help="results.jsonl of a screening: take only the tasks it failed")
    ap.add_argument("--attempts", type=int, default=3)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--timeout", type=int, default=900)
    args = ap.parse_args()

    work = Path(args.work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    dirs = [p for p in sorted((BENCH / "tasks").iterdir())
            if p.is_dir() and (p / "grader.py").is_file() and fnmatch.fnmatch(p.name, args.tasks)]
    if args.only:
        failed = set()
        for line in Path(args.only).read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r.get("passed") is False:
                failed.add(r["task_id"])
        dirs = [p for p in dirs if p.name in failed]
    done: dict[str, bool] = {}
    log = work / "solvable.jsonl"
    if log.is_file():
        for line in log.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            done[r["task_id"]] = done.get(r["task_id"]) or r.get("passed") is True
    todo = [p for p in dirs if not done.get(p.name)]
    print(f"{len(todo)} tasks to solve, {args.workers} at a time, up to {args.attempts} attempts each", flush=True)

    def run(task_dir: Path) -> dict:
        record = {}
        for attempt in range(1, args.attempts + 1):
            record = solve(task_dir, attempt, work, args.timeout)
            if record.get("passed") is True:
                break
        return record

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        records = [f.result() for f in as_completed([pool.submit(run, td) for td in todo])]
    passed = sorted(r["task_id"] for r in records if r.get("passed") is True)
    unknown = sorted(r["task_id"] for r in records if r.get("passed") is None)
    print(f"\nsolved {len(passed)} of {len(records)}; unsolved: {[r['task_id'] for r in records if r.get('passed') is False]}"
          + (f"; unknown: {unknown}" if unknown else ""), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
