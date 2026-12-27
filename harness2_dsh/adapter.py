"""DshTaskAdapter: a generic single-task BenchmarkAdapter executed by DSH headless runs.

This is the "generic adapter" the original package does not ship (it only ships three
benchmark adapters). It plugs into the unmodified ``harness2.core.schedule.run_task``:

* one task = a task prompt plus an optional source directory;
* every rollout runs ``dsh --profile <profile> --json`` inside a fresh copy of the source
  directory with the candidate harness materialised into the workspace root
  (``AGENTS.md``, ``.agents/skills/...``, ``scripts/...`` -- what DSH reads natively);
* the DSH ``--json`` event stream is stored as ``stream.jsonl`` and rendered into the
  shared ``[ACTION]`` / ``[OBSERVATION]`` / ``[THINKING]`` / ``[ASSISTANT]`` grammar;
* deliverables are the answer (``final`` event text) plus every file the rollout created
    or changed outside the harness tree;
* with a ``verifier`` (a bench-style ``grader.py``), every finished rollout is checked once and
    the ruling is stored as ``verification.json`` beside ``done.json``: it opens the rollout
    text the proposers read (``verifier.render_block``), answers ``score()`` for the original
    judge, and gates adoption (``verifier.install_selection_guard``). Without a verifier none
    of this happens and the adapter behaves exactly as before.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import threading
import time
import uuid
from pathlib import Path

from harness2 import config
from harness2.core import tree as HT
from harness2.core.spec import BenchPrompts, BenchSpec, ChannelSpec

from .channel import DEFAULT_PROFILE, _run_bounded, find_dsh_cli, parse_dsh_stream
from .surface import DSH_SURFACE, DshSubstrate
from .verifier import RECORD as VERIFICATION
from .verifier import check_command, parse_output, render_block

DEFAULT_BASE_AGENTS = (
    "Work carefully in the workspace. Read TASK.md first, carry out the task, "
    "produce the requested deliverables, and finish with the final answer.\n"
    "\n"
    "Before your final answer, verify the saved deliverables against every explicit "
    "requirement in the task. Re-read each delivered file; run programs on representative "
    "inputs; mechanically check counts, formatting, separators, required opening words, "
    "and file names. A successful write call does not prove the file matches. If "
    "verification finds a mismatch, fix it and verify again before replying.\n"
    "\n"
    "If the task requires a paragraph to start with a particular word, make that word the "
    "exact first whitespace-delimited token: put no colon, comma, period, quotes, "
    "asterisks or other punctuation immediately after it.\n"
)

ROLLOUT_PROMPT = (
    "Read TASK.md in the workspace and carry out the task it describes. "
    "Produce the requested deliverables in the workspace, then reply with your final answer."
)

DEFAULT_WORK_DESC = (
    "complete tasks given as a TASK.md plus source files in the workspace, producing the "
    "requested deliverables in the workspace and a final answer"
)

# Heavy / VCS / cache directories never copied into a rollout workspace.
_IGNORE = shutil.ignore_patterns(
    ".git", "node_modules", ".venv", "__pycache__", ".pytest_cache", ".mypy_cache",
    ".ruff_cache", ".dsh",
)

_TRUNC_FMT = "…(+{n} chars — render truncation)"


def _clip(s, n: int) -> str:
    s = "" if s is None else str(s)
    s = s.replace("\x00", "")
    if n <= 0 or len(s) <= n:
        return s
    return s[:n] + _TRUNC_FMT.format(n=len(s) - n)


def render_dsh_stream(
    path: Path, *, obs_trunc: int, max_chars: int = 200_000, args_trunc: int = 400
) -> str:
    """Render DSH ``--json`` NDJSON events into the shared trajectory grammar."""
    try:
        raw = Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        return f"(failed to read trajectory: {e})"
    lines: list[str] = []
    for ln in raw.splitlines():
        ln = ln.strip()
        if not ln.startswith("{"):
            continue
        try:
            ev = json.loads(ln)
        except json.JSONDecodeError:
            continue
        if not isinstance(ev, dict):
            continue
        kind = ev.get("type")
        if kind == "thinking":
            txt = ev.get("text")
            if isinstance(txt, str) and txt.strip():
                lines.append(f"[THINKING] {_clip(txt, obs_trunc)}")
        elif kind == "text":
            txt = ev.get("text")
            if isinstance(txt, str) and txt.strip():
                lines.append(f"[ASSISTANT] {_clip(txt, obs_trunc)}")
        elif kind == "tool_call":
            name = ev.get("tool") or "tool"
            tin = ev.get("input")
            args = json.dumps(tin, default=str, ensure_ascii=False) if tin is not None else ""
            lines.append(f"[ACTION] {name}({_clip(args, args_trunc)})")
        elif kind == "tool_result":
            body = ev.get("result")
            if ev.get("status") == "error":
                lines.append(
                    f"[OBSERVATION ERROR] {_clip(ev.get('error') or body, obs_trunc)}"
                )
            else:
                lines.append(f"[OBSERVATION] {_clip(body, obs_trunc)}")
        elif kind == "error":
            lines.append(f"[ERROR] {_clip(ev.get('message'), 300)}")
        # session / status / final are bookkeeping, not trajectory content
    rendered = "\n".join(lines).strip()
    if not rendered:
        return "(no parseable events in trajectory)"
    if len(rendered) > max_chars:
        dropped = len(rendered) - max_chars
        rendered = rendered[:max_chars] + "\n" + _TRUNC_FMT.format(n=dropped)
    return rendered


def _snapshot(root: Path) -> dict[str, str]:
    """rel path -> sha1 for every file under root."""
    out: dict[str, str] = {}
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = str(p.relative_to(root)).replace("\\", "/")
        try:
            out[rel] = hashlib.sha1(p.read_bytes()).hexdigest()
        except OSError:
            continue
    return out


def _read_text(p: Path, limit: int = 60_000) -> str:
    try:
        data = p.read_bytes()
    except OSError as e:
        return f"(unreadable: {e})"
    if b"\x00" in data[:2048]:
        return f"(binary file, {len(data)} bytes)"
    txt = data.decode("utf-8", errors="replace")
    if len(txt) > limit:
        txt = txt[:limit] + _TRUNC_FMT.format(n=len(txt) - limit)
    return txt


class DshTaskAdapter:
    """Generic single-task BenchmarkAdapter executed through the DSH headless runner."""

    def __init__(
        self,
        *,
        runs_root: Path,
        task_text: str,
        source_dir: Path | None = None,
        task_id: str = "task-1",
        domain: str = "general",
        work_desc: str = "",
        timeout: int = 1800,
        dsh_profile: str = DEFAULT_PROFILE,
        dsh_cli: str = "",
        model: str = "dsh",
        base_agents: str | None = None,
        verifier: str | None = None,
        verify_timeout: int = 180,
        anchors: list[dict] | None = None,
        anchor_limit: int = 3,
        anchor_min_passes: int = 1,
    ):
        self.root = Path(runs_root)
        self.task_id = task_id
        self.domain = domain or "general"
        self._task_text = task_text
        self._source = Path(source_dir) if source_dir else None
        self.timeout = int(timeout)
        self.dsh_profile = dsh_profile or DEFAULT_PROFILE
        self.dsh_cli = dsh_cli or ""
        self.verifier = _resolve_verifier(verifier)
        self._verifier_sha1 = (
            hashlib.sha1(self.verifier.read_bytes()).hexdigest() if self.verifier else ""
        )
        self.verify_timeout = int(verify_timeout)
        # Earlier tasks of this domain, for the adoption gate (see ``regression_gate``).
        self.anchors = [dict(a) for a in (anchors or [])]
        self.anchor_limit = int(anchor_limit)
        self.anchor_min_passes = int(anchor_min_passes)
        self.substrate = DshSubstrate()
        channel = ChannelSpec("dsh", model or "dsh", timeout=max(3600, int(timeout) * 2))
        self.spec = BenchSpec(
            name="task",
            runs_root=self.root / "runs",
            install_mode="codex_root",
            prompts=BenchPrompts(work=(work_desc.strip() or DEFAULT_WORK_DESC)),
            channels={"proposer": channel, "selector": channel},
            allow_subagents=False,
        )
        base_text = base_agents if (base_agents and base_agents.strip()) else DEFAULT_BASE_AGENTS
        self.base_agents_text = base_text
        self._base_dir = _store_base_harness(self.root, base_text)

    # ---- BenchmarkAdapter protocol -------------------------------------------------

    def tasks(self, split: str = "all") -> list[str]:
        return [self.task_id]

    def domain_of(self, task_id: str) -> str:
        return self.domain

    def task_prompt(self, task_id: str) -> str:
        return self._task_text

    def task_files(self, task_id: str) -> Path | None:
        return self._source

    def base_harness(self) -> Path:
        return self._base_dir

    def validate_tree(self, harness: HT.Tree) -> None:
        # Surface validation (always-on cap, non-empty AGENTS.md, skill frontmatter,
        # trigger lines, script refs) is already done by harness2.core.tree.validate.
        if not self.verifier:
            return None
        marks = sorted(
            {self.verifier.name, str(self.verifier), self.verifier.as_posix()},
            key=len,
            reverse=True,
        )
        problems = []
        for rel, body in sorted(harness.items()):
            text = str(body).replace("\\\\", "\\")
            hits = sorted({m for m in marks if m in text})
            if hits:
                problems.append(
                    f"`{rel}` names the verifier ({', '.join(repr(h) for h in hits)}). The "
                    "harness must work where no verifier exists: write the rule or self-check "
                    "itself, not where the answer is checked."
                )
        if problems:
            raise ValueError("\n".join(problems))
        return None

    def execute(
        self, task_id: str, harness_dir: Path | None, run_id: str, *, timeout: int | None = None
    ) -> Path:
        run_dir = self.root / "executions" / run_id
        if (run_dir / "done.json").is_file():
            return run_dir
        if run_dir.exists():
            shutil.rmtree(run_dir, ignore_errors=True)
        run_dir.mkdir(parents=True, exist_ok=True)
        ws = run_dir / "workspace"
        if self._source and self._source.is_dir():
            shutil.copytree(self._source, ws, ignore=_IGNORE, dirs_exist_ok=True)
        else:
            ws.mkdir(parents=True, exist_ok=True)

        # `harness_dir=None` is the protocol's "unmodified base harness", and on this surface
        # that is the adapter's own base tree: a base rollout must run with the same AGENTS.md
        # the candidates inherit (and that a bench baseline carries), or "base" names two
        # different harnesses.
        if harness_dir is None:
            harness_dir = self.base_harness()
        harness_files: list[str] = []
        if harness_dir is not None and Path(harness_dir).is_dir():
            t = HT.read_tree(DSH_SURFACE, harness_dir)
            HT.write_tree(DSH_SURFACE, t, ws, stubs=False)
            harness_files = sorted(t)
        (ws / "TASK.md").write_text(self._task_text, encoding="utf-8")
        before = _snapshot(ws)

        cmd = [find_dsh_cli(self.dsh_cli or None), "--profile", self.dsh_profile, "--json", ROLLOUT_PROMPT]
        wall = int(timeout or self.timeout)
        try:
            stdout, stderr, rc = _run_bounded(cmd, ws, config.scrub_env(), wall)
        except Exception as exc:  # timeout or spawn failure: keep a readable run dir
            (run_dir / "error.txt").write_text(f"{type(exc).__name__}: {exc}", encoding="utf-8")
            (run_dir / "answer.md").write_text("", encoding="utf-8")
            (run_dir / "deliverables.json").write_text("{}", encoding="utf-8")
            (run_dir / "done.json").write_text(
                json.dumps({"ok": False, "error": f"{type(exc).__name__}: {exc}"}), encoding="utf-8"
            )
            self._check(run_dir)
            return run_dir

        (run_dir / "stream.jsonl").write_text(stdout or "", encoding="utf-8")
        (run_dir / "stderr.log").write_text(stderr or "", encoding="utf-8")
        parsed = parse_dsh_stream(stdout or "")
        (run_dir / "answer.md").write_text(parsed["final_text"] or "", encoding="utf-8")

        after = _snapshot(ws)
        excluded = set(harness_files) | {"TASK.md"}
        files: dict[str, str] = {}
        changed: list[str] = []
        for rel, digest in sorted(after.items()):
            if rel in excluded or before.get(rel) == digest:
                continue
            changed.append(rel)
            files[rel] = _read_text(ws / rel)
        deleted = sorted(r for r in before if r not in after and r not in excluded)
        (run_dir / "deliverables.json").write_text(
            json.dumps({"files": files, "changed": changed, "deleted": deleted}, ensure_ascii=False, indent=1),
            encoding="utf-8",
        )
        (run_dir / "done.json").write_text(
            json.dumps(
                {
                    "ok": not parsed["error"],
                    "rc": rc,
                    "error": parsed["error"],
                    "events": parsed["events"],
                    "tool_calls": parsed["tool_calls"],
                }
            ),
            encoding="utf-8",
        )
        self._check(run_dir)
        return run_dir

    def _check(self, run_dir: Path) -> dict:
        """Verify a finished rollout; a verifier problem is recorded, never raised."""
        if not self.verifier:
            return {}
        try:
            return self._verify(run_dir)
        except Exception as exc:  # the rollout is done; its ruling is only evidence about it
            return {"passed": None, "error": f"{type(exc).__name__}: {exc}"[:500]}

    def _verify(self, run_dir: Path) -> dict:
        """Rule on a finished rollout and keep the record beside ``done.json``.

        Idempotent for one verifier: a cached record is reused only when it was made by the same
        grader bytes, so resuming with a changed grader rules again instead of serving the past.
        """
        path = run_dir / VERIFICATION
        cached = _read_json(path)
        if (
            isinstance(cached, dict)
            and "passed" in cached
            and cached.get("verifier_sha1") == self._verifier_sha1
        ):
            return cached
        record = {
            "passed": None,
            "failed": [],
            "n_passed": 0,
            "n_criteria": 0,
            "notes": [],
            "error": "the rollout left no workspace to check",
        }
        ws = run_dir / "workspace"
        t0 = time.time()
        if ws.is_dir():
            try:
                stdout, stderr, rc = _run_bounded(
                    check_command(self.verifier, ws), run_dir, config.scrub_env(), self.verify_timeout
                )
                record = parse_output(stdout, stderr, rc)
            except Exception as exc:  # a verifier that crashes or hangs is evidence, not a dead run
                record["error"] = f"{type(exc).__name__}: {exc}"[:500]
        record["wall_s"] = round(time.time() - t0, 1)
        record["verifier"] = self.verifier.name
        record["verifier_sha1"] = self._verifier_sha1
        try:
            path.write_text(json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")
        except OSError:
            pass
        return record

    def verification(self, run_dir: Path) -> dict:
        """The ruling on one rollout: cached, computed for a run that predates it, else ``{}``."""
        run_dir = Path(run_dir)
        if not self.verifier or not (run_dir / "done.json").is_file():
            return {}
        return self._verify(run_dir)

    def base_run_dirs(self, task_id: str) -> list[tuple[str, str, Path]]:
        """``(label, run_id, run_dir)`` for every finished base rollout of this task, any mode."""
        out: list[tuple[str, str, Path]] = []
        root = self.root / "executions"
        if root.is_dir():
            for ns in sorted(p for p in root.iterdir() if p.is_dir()):
                if not (ns / task_id).is_dir():
                    continue
                for p in sorted((ns / task_id).iterdir()):
                    if p.is_dir() and p.name.startswith("base") and (p / "done.json").is_file():
                        out.append((p.name, f"{ns.name}/{task_id}/{p.name}", p))
        return out

    def verification_table(self, task_id: str) -> dict[str, dict]:
        """``label -> ruling`` for every finished rollout of this task; later modes win."""
        out: dict[str, dict] = {}
        root = self.root / "executions"
        if root.is_dir():
            for done in sorted(root.glob(f"*/{task_id}/*/done.json")):
                rec = self._check(done.parent)
                if rec:
                    out[done.parent.name] = {
                        "passed": rec.get("passed"),
                        "failed": rec.get("failed") or [],
                    }
        return out

    def regression_gate(self, harness_dir: Path) -> tuple[bool, str]:
        """Adoption gate: re-run a candidate harness on earlier tasks whose base rollout was
        accepted, so a rule learned on this task cannot silently break them.

        These tasks are not deterministic -- one harness passes a rollout and fails the next --
        so a single failure proves nothing. An anchor counts against the candidate only when the
        failure repeats: the candidate fails it twice in a row while the base harness passes it
        twice in a row. Anchors the base has passed ``anchor_min_passes`` times (``base_passes``)
        are used when there are enough of them, otherwise every accepted anchor; which ``limit``
        of them is ``_pick_anchors``' call. Returns ``(adopt?, notes)``.
        """
        anchors = [a for a in self.anchors if a.get("base_accepted")]
        if not anchors:
            return True, "adoption gate: no earlier task with an accepted base rollout"
        steady = [a for a in anchors if int(a.get("base_passes") or 1) >= self.anchor_min_passes]
        pool = steady or anchors
        picked = _pick_anchors(pool, self.anchor_limit)
        notes: list[str] = []
        broke: list[str] = []
        for a in picked:
            cand = self._anchor_ruling(a, harness_dir, "cand")
            line = f"{a['task_id']}: candidate {_ruling_word(cand)}"
            if cand is not True:
                again = self._anchor_ruling(a, harness_dir, "cand-again")
                line += f", candidate again {_ruling_word(again)}"
                if again is False:  # a retry that passes was the task's noise; no base rollout is spent on it
                    base = self._anchor_ruling(a, None, "base")
                    base_again = self._anchor_ruling(a, None, "base-again") if base is True else None
                    line += f", base {_ruling_word(base)}"
                    if base_again is not None:
                        line += f", base again {_ruling_word(base_again)}"
                    if base is True and base_again is True:
                        broke.append(str(a["task_id"]))
            notes.append(line)
        summary = "adoption gate: " + "; ".join(notes)
        if not steady:
            summary += " (no anchor the base passed repeatedly; every accepted anchor was used)"
        if broke:
            return False, summary + f" -- rejected, it broke {', '.join(broke)}"
        return True, summary

    def _anchor_ruling(self, anchor: dict, harness_dir: Path | None, tag: str) -> bool | None:
        """One fresh rollout of an anchor task under ``harness_dir`` (``None``: the base); its ruling."""
        sub = DshTaskAdapter(
            runs_root=self.root / "gate",
            task_text=str(anchor["task"]),
            source_dir=Path(anchor["workspace"]) if anchor.get("workspace") else None,
            task_id=str(anchor["task_id"]),
            domain=self.domain,
            timeout=self.timeout,
            dsh_profile=self.dsh_profile,
            dsh_cli=self.dsh_cli,
            base_agents=self.base_agents_text,
            verifier=anchor.get("verifier") or None,
            verify_timeout=self.verify_timeout,
        )
        run_id = f"{self.task_id}/{anchor['task_id']}/{tag}-{time.time_ns()}"
        rd = sub.execute(anchor["task_id"], Path(harness_dir) if harness_dir else None, run_id)
        rec = sub.verification(rd)
        return None if not rec or rec.get("passed") is None else bool(rec["passed"])

    def delivered(self, run_dir: Path) -> bool:
        run_dir = Path(run_dir)
        ans = run_dir / "answer.md"
        if ans.is_file() and ans.read_text(encoding="utf-8", errors="replace").strip():
            return True
        d = self._deliverables(run_dir)
        return bool(d.get("files") or d.get("changed"))

    def trajectory(self, run_dir: Path, *, obs_trunc: int) -> str:
        run_dir = Path(run_dir)
        err = run_dir / "error.txt"
        if err.is_file() and not (run_dir / "stream.jsonl").is_file():
            return f"[ERROR] {err.read_text(encoding='utf-8', errors='replace')[:1000]}"
        body = render_dsh_stream(run_dir / "stream.jsonl", obs_trunc=obs_trunc)
        if not self.verifier:
            return body
        block = render_block(self.verification(run_dir))
        return f"{block}\n{body}" if block else body

    def _deliverables(self, run_dir: Path) -> dict:
        p = Path(run_dir) / "deliverables.json"
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, json.JSONDecodeError):
            return {}

    def deliverable_files(self, run_dir: Path) -> dict[str, str]:
        run_dir = Path(run_dir)
        out: dict[str, str] = {}
        ans = run_dir / "answer.md"
        if ans.is_file():
            out["answer.md"] = ans.read_text(encoding="utf-8", errors="replace")
        data = self._deliverables(run_dir)
        files = data.get("files") if isinstance(data.get("files"), dict) else {}
        for rel, txt in files.items():
            key = rel if rel != "answer.md" else "workspace/answer.md"
            out[key] = str(txt)
        if data.get("deleted"):
            out["_deleted.txt"] = "\n".join(str(x) for x in data["deleted"])
        return out

    def deliverable_text(self, run_dir: Path) -> str:
        parts: list[str] = []
        for name, txt in self.deliverable_files(run_dir).items():
            if name.startswith("_") or name == "answer.md":
                continue
            parts.append(f"--- file: {name} ---\n{txt}")
        ans = self.deliverable_files(run_dir).get("answer.md", "")
        head = f"--- answer ---\n{ans}" if ans.strip() else ""
        return "\n\n".join([p for p in (head, *parts) if p.strip()])

    def score(self, run_dir: Path, task_id: str) -> dict | None:
        # Without a verifier an ad-hoc task carries no automated judge; judging is the user's
        # call. With one, the ruling is the judge's format for core.judge (None is excluded from
        # the denominator, never counted as zero).
        rec = self.verification(run_dir)
        if not rec or rec.get("passed") is None:
            return None
        return {
            "n_passed": int(rec.get("n_passed") or 0),
            "n_criteria": max(1, int(rec.get("n_criteria") or 1)),
            "all_pass": bool(rec["passed"]),
            "failed": list(rec.get("failed") or []),
        }


_base_lock = threading.Lock()


def _store_base_harness(root: Path, text: str) -> Path:
    """Write the base harness of one ``AGENTS.md`` text once and return its directory.

    Adapters that share a runs root are built at the same moment (a screening pool, the
    adoption gate), so the base directory is keyed by the text -- two different base texts
    never overwrite each other -- and is written whole or not at all: a rollout that reads it
    meanwhile finds either the finished file or none to replace.
    """
    base = root / "base" / hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]
    target = base / "AGENTS.md"
    with _base_lock:
        try:
            if target.read_text(encoding="utf-8") == text:
                return base
        except OSError:
            pass
        base.mkdir(parents=True, exist_ok=True)
        tmp = base.parent / f".{base.name}.{uuid.uuid4().hex}.tmp"
        tmp.write_text(text, encoding="utf-8")
        for attempt in range(200):  # Windows refuses to replace a file another process is reading
            try:
                os.replace(tmp, target)
                break
            except PermissionError:
                if attempt == 199:
                    tmp.unlink(missing_ok=True)
                    raise
                time.sleep(0.05)
    return base


def _pick_anchors(pool: list[dict], limit: int) -> list[dict]:
    """The anchors an adoption is re-checked on: what few anchors exercise comes first.

    An anchor may carry ``tags`` -- the constraints it exercises and the values a rule could be
    written against (``multiple_sections:SECTION``). A gate is blind to whatever no chosen anchor
    covers: a harness that spells the section marker ``Section`` passes three anchors that all
    use ``Section``. So each step takes the anchor that adds the most tags not yet covered,
    counting a tag by how rare it is among the anchors; the newest anchor wins ties. Anchors
    without tags give the latest ``limit`` of them.
    """
    if limit <= 0 or len(pool) <= limit:
        return list(pool)
    tags = [set(a.get("tags") or ()) for a in pool]
    frequency: dict[str, int] = {}
    for ts in tags:
        for t in ts:
            frequency[t] = frequency.get(t, 0) + 1
    if not frequency:
        return list(pool[-limit:])
    chosen: list[int] = []
    covered: set[str] = set()
    while len(chosen) < limit:
        rest = [i for i in range(len(pool)) if i not in chosen]
        pick = max(
            rest,
            key=lambda i: (round(sum(1 / frequency[t] for t in tags[i] - covered), 9), i),
        )
        chosen.append(pick)
        covered |= tags[pick]
    return [pool[i] for i in chosen]


def _ruling_word(passed: bool | None) -> str:
    return {True: "ACCEPTED", False: "REJECTED"}.get(passed, "UNKNOWN")


def _resolve_verifier(verifier: str | None) -> Path | None:
    if not verifier or not str(verifier).strip():
        return None
    path = Path(str(verifier).strip()).expanduser().resolve()
    if not path.is_file() or path.suffix != ".py":
        raise ValueError(f"verifier must be an existing grader .py file, got {verifier!r}")
    return path


def _read_json(path: Path) -> object:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None