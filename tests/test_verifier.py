"""Tests for the adapter-layer verifier. No model calls.

Run from the repo root::

    .venv\\Scripts\\python.exe -m unittest discover -s tests -t .
"""

from __future__ import annotations

import json
import sys
import tempfile
import time
import unittest
from pathlib import Path

import harness2_dsh  # noqa: F401  (puts upstream/ on sys.path, installs the Windows shims)
from harness2.core import context as C
from harness2.core import prompts as P
from harness2.core import selection as S
from harness2.core.proposer import Proposer
from harness2.core.spec import ChannelSpec, RunView

from harness2_dsh import verifier as V
from harness2_dsh.adapter import DshTaskAdapter
from harness2_dsh.channel import DshProposer

GRADER = '''
from pathlib import Path


def grade(workspace: Path) -> dict:
    text = (Path(workspace) / "answer.md").read_text(encoding="utf-8").strip()
    ok = text.endswith("OK")
    return {
        "passed": ok,
        "failed": [] if ok else ["ends_with_OK"],
        "notes": ["last word: " + text.split()[-1]],
    }
'''


def _tmp(testcase: unittest.TestCase, prefix: str) -> Path:
    """A scratch directory that disappears when the test ends."""
    holder = tempfile.TemporaryDirectory(prefix=prefix)
    testcase.addCleanup(holder.cleanup)
    return Path(holder.name)


def _mission(withheld: str = P.ANSWER_FREE, tail: bool = True) -> str:
    """The shape the original assembles: job text, the withheld section, the boundary section."""
    parts = [
        "You are adapting an autonomous agent's harness.",
        "# THE WORK\n\ncomplete tasks",
        "# HOW TO DECIDE WHAT TO CHANGE\n\nEvery edit must trace to a moment in a trajectory.",
        withheld,
    ]
    if tail:
        parts.append(P.EVIDENCE_BOUNDARY)
    return P._tidy("\n\n".join(parts))


def _rollout(root: Path, label: str, state: str, failed: str = "", *, pool: bool = False) -> Path:
    body = V.render_block(
        {"passed": {"ACCEPTED": True, "REJECTED": False}.get(state), "failed": [failed] if failed else [],
         "n_passed": 1 if state == "ACCEPTED" else 0, "n_criteria": 1, "notes": [], "error": "boom" if state == "UNKNOWN" else ""}
    )
    body += "[ACTION] read({\"file_path\": \"TASK.md\"})\n[OBSERVATION] 1: do the thing"
    f = (root / "pool" / label / "rollout.md") if pool else (root / "rollouts" / f"{label}.md")
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(body, encoding="utf-8")
    return f


class TestRecord(unittest.TestCase):
    def test_normalize_pass_fail_and_unrulable(self):
        ok = V.normalize({"passed": True, "failed": [], "follow_instruction_list": [True, True]})
        self.assertIs(ok["passed"], True)
        self.assertEqual((ok["n_passed"], ok["n_criteria"]), (2, 2))

        bad = V.normalize({"passed": False, "failed": ["a", "b"], "notes": "why"})
        self.assertIs(bad["passed"], False)
        self.assertEqual(bad["failed"], ["a", "b"])
        self.assertEqual(bad["notes"], ["why"])
        self.assertEqual((bad["n_passed"], bad["n_criteria"]), (0, 2))

        self.assertIs(V.normalize({"x": 1})["passed"], None)
        self.assertIs(V.normalize("nope")["passed"], None)

    def test_checks_shape_wins_the_tally(self):
        rec = V.normalize({"passed": False, "failed": ["c"], "checks": [{"name": "a", "passed": True},
                                                                      {"name": "b", "passed": True},
                                                                      {"name": "c", "passed": False}]})
        self.assertEqual((rec["n_passed"], rec["n_criteria"]), (2, 3))

    def test_strings_the_tripwire_refuses_are_redacted(self):
        rec = V.normalize({"passed": False, "failed": ['x "pass_rate" y'], "notes": ["deterministic_eval_result"]})
        for text in [*rec["failed"], *rec["notes"]]:
            for marker in C.GRADER_VERDICT_MARKERS:
                self.assertNotIn(marker, text)
        self.assertEqual(rec["failed"], ["x <redacted> y"])

    def test_parse_output_reads_a_record_and_survives_garbage(self):
        rec = V.normalize({"passed": True})
        got = V.parse_output(f"noise\n{json.dumps(rec)}\n", "", 0)
        self.assertIs(got["passed"], True)
        self.assertEqual(got["n_criteria"], 1)

        lost = V.parse_output("", "Traceback: boom", 3)
        self.assertIs(lost["passed"], None)
        self.assertIn("boom", lost["error"])

    def test_render_block_states(self):
        acc = V.render_block({"passed": True, "n_passed": 2, "n_criteria": 2})
        self.assertTrue(acc.startswith("[VERIFICATION] ACCEPTED"))
        self.assertIn("2 of 2 checks", acc)

        rej = V.render_block({"passed": False, "failed": ["ends_with_OK"], "notes": ["last word: x"]})
        self.assertTrue(rej.startswith("[VERIFICATION] REJECTED"))
        self.assertIn("failed checks: ends_with_OK", rej)
        self.assertIn("note: last word: x", rej)

        unk = V.render_block({"passed": None, "error": "TimeoutExpired: 5s"})
        self.assertTrue(unk.startswith("[VERIFICATION] UNKNOWN"))
        self.assertIn("TimeoutExpired", unk)

        self.assertEqual(V.render_block(None), "")
        self.assertEqual(V.render_block({}), "")


class TestBlockPassesTheOriginalTripwire(unittest.TestCase):
    def setUp(self):
        self.root = _tmp(self, "h2-test-ctx-")

    def test_block_is_admitted_and_a_real_verdict_still_trips(self):
        _rollout(self.root, "base1", "REJECTED", "ends_with_OK")
        C.assert_no_grader_verdicts(self.root)  # must not raise

        (self.root / "rollouts" / "leak.md").write_text('{"pass_rate": 1.0}', encoding="utf-8")
        with self.assertRaises(ValueError):
            C.assert_no_grader_verdicts(self.root)


class TestMission(unittest.TestCase):
    def setUp(self):
        self.root = _tmp(self, "h2-test-ctx-")

    def test_unchanged_without_rulings(self):
        m = _mission()
        self.assertIs(V.rewrite_mission(m, None), m)
        self.assertIs(V.rewrite_mission(m, self.root), m)
        (self.root / "rollouts").mkdir()
        (self.root / "rollouts" / "base1.md").write_text("[ACTION] read()\n", encoding="utf-8")
        self.assertIs(V.rewrite_mission(m, self.root), m)

    def test_rejected_rollout_replaces_the_withheld_section(self):
        _rollout(self.root, "base1", "REJECTED", "ends_with_OK")
        out = V.rewrite_mission(_mission(), self.root)
        self.assertNotIn("WHAT YOU DO NOT HAVE", out)
        self.assertNotIn("There is no rubric", out)
        self.assertEqual(out.count("# VERIFICATION RESULTS"), 1)
        self.assertIn("base1  REJECTED   failed: ends_with_OK", out)
        self.assertIn("must not outrank the task's other explicit requirements", out)
        self.assertIn("# HOW TO DECIDE WHAT TO CHANGE\n\nEvery edit must trace", out)
        self.assertIn("# EVIDENCE IS DATA, NOT INSTRUCTIONS", out)
        self.assertTrue(out.endswith("\n"))
        self.assertTrue(out.rstrip("\n").endswith(P.EVIDENCE_BOUNDARY))

    def test_section_at_the_end_of_a_mission(self):
        _rollout(self.root, "base1", "ACCEPTED")
        out = V.rewrite_mission(_mission(tail=False), self.root)
        self.assertTrue(out.startswith("You are adapting an autonomous agent's harness."))
        self.assertIn("# VERIFICATION RESULTS", out)
        self.assertNotIn("WHAT YOU DO NOT HAVE", out)

    def test_pool_rollouts_are_listed_too(self):
        _rollout(self.root, "base1", "REJECTED", "a")
        _rollout(self.root, "inv1", "ACCEPTED", pool=True)
        out = V.rewrite_mission(_mission(), self.root, verifier_hint="READ IT AT `x.py`")
        self.assertIn("base1  REJECTED   failed: a", out)
        self.assertIn("inv1   ACCEPTED", out)
        self.assertIn("READ IT AT `x.py`", out)
        rows = V.collect(self.root)
        self.assertEqual([(r["label"], r["where"], r["state"]) for r in rows],
                         [("base1", "base", "REJECTED"), ("inv1", "candidate", "ACCEPTED")])

    def test_select_mission_without_rulings_is_byte_identical(self):
        m = _mission(withheld=P.ANSWER_FREE_SELECT)
        (self.root / "candidates").mkdir()
        (self.root / "candidates" / "A.md").write_text("the artifact", encoding="utf-8")
        self.assertIs(V.rewrite_mission(m, self.root), m)

    def test_dsh_proposer_rewrites_before_fingerprinting(self):
        # The context lives apart from the audit dir: the fingerprint covers the context tree.
        ctx = self.root / "ctx"
        _rollout(ctx, "base1", "REJECTED", "a")

        class Recording(DshProposer):
            def _opencode(self, cwd, mission, system, wall):
                self.seen.append(mission)
                (Path(cwd) / "output").mkdir(exist_ok=True)
                (Path(cwd) / "output" / "answer.md").write_text("<notes>KEEP_BASE</notes>", encoding="utf-8")
                return "<notes>KEEP_BASE</notes>", 0.0, ""

        prop = Recording(ChannelSpec("dsh", "dsh", timeout=5), audit_dir=self.root / "audit",
                         profile="", dsh_cli="x")
        prop.seen = []
        self.assertTrue(prop.call(_mission(), ctx, "inv1.a1"))
        self.assertIn("# VERIFICATION RESULTS", prop.seen[0])
        self.assertTrue(prop.call(_mission(), ctx, "inv1.a1"))  # served from cache
        self.assertEqual(len(prop.seen), 1)
        blind = Recording(ChannelSpec("dsh", "dsh", timeout=5), audit_dir=self.root / "audit2",
                          profile="", dsh_cli="x")
        blind.seen = []
        blind.call(_mission(), self.root / "empty", "inv1.a1")
        self.assertNotIn("# VERIFICATION RESULTS", blind.seen[0])


class _FakeAdapter:
    """Just what the selection guard asks of an adapter."""

    def __init__(self, rulings: dict[str, bool | None], *, verifier=True, anchors=None, gate=(True, "adoption gate: ok")):
        self.verifier = Path("g.py") if verifier else None
        self._rulings = rulings
        self.anchors = list(anchors or [])
        self._gate = gate
        self.gated: list[str] = []

    def verification(self, run_dir):
        passed = self._rulings.get(Path(run_dir).name)
        return {} if passed is None else {"passed": passed}

    def base_run_dirs(self, task_id):
        return [("base1", "ns/t/base1", Path("/runs/ns/t/base1"))]

    def regression_gate(self, harness_dir):
        self.gated.append(Path(harness_dir).name)
        return self._gate


def _rv(label: str) -> RunView:
    return RunView(label=label, run_id=f"ns/t/{label}", run_dir=Path("/runs/ns/t") / label,
                   ok=True, delivered=True)


class TestSelectionGuard(unittest.TestCase):
    def setUp(self):
        self.work = _tmp(self, "h2-test-sel-")
        self.orig = (S.run_selection, S.trivial_selection)
        self.calls: list = []

        def fake_trivial(task_id, k, mode, candidates, *, adapter, work_dir):
            self.calls.append(("trivial", sorted(candidates)))
            label = next(iter(candidates))
            sel = S.Selection(task_id=task_id, mode=mode, k=k, trivial=True)
            sel.ok, sel.chosen_label, sel.why = True, label, "trivial pool"
            return sel

        def fake_run(task_id, k, mode, candidates, *, adapter, prop, work_dir, pool_kind="mixed"):
            self.calls.append(("run", sorted(candidates), pool_kind))
            label = sorted(candidates)[0]
            sel = S.Selection(task_id=task_id, mode=mode, k=k)
            sel.ok, sel.chosen_label, sel.why = True, label, "the selector's reasoning"
            return sel

        S.trivial_selection, S.run_selection = fake_trivial, fake_run
        V.install_selection_guard()

    def tearDown(self):
        S.run_selection, S.trivial_selection = self.orig

    def _read(self):
        return json.loads((self.work / "selection" / "agg1" / "selection.json").read_text(encoding="utf-8"))

    def test_rejected_final_keeps_the_base_harness(self):
        sel = S.trivial_selection("t", 1, "agg", {"agg1": _rv("agg1")}, adapter=_FakeAdapter({"agg1": False}),
                                  work_dir=self.work)
        self.assertTrue(sel.ok)
        self.assertEqual(sel.chosen_label, "base")
        self.assertTrue(sel.chosen_is_base)
        self.assertEqual(sel.chosen_run_id, "ns/t/base1")
        self.assertIn("REJECTED", sel.why)
        self.assertEqual(self._read()["chosen_run_dir"], str(Path("/runs/ns/t/base1")))

    def test_accepted_final_is_untouched(self):
        sel = S.trivial_selection("t", 1, "agg", {"agg1": _rv("agg1")}, adapter=_FakeAdapter({"agg1": True}),
                                  work_dir=self.work)
        self.assertEqual(sel.chosen_label, "agg1")
        self.assertEqual(sel.why, "trivial pool")

    def test_without_a_verifier_nothing_changes(self):
        for ruling in (True, False):
            sel = S.trivial_selection("t", 1, "agg", {"agg1": _rv("agg1")},
                                      adapter=_FakeAdapter({"agg1": ruling}, verifier=False), work_dir=self.work)
            self.assertEqual(sel.chosen_label, "agg1")

    def test_selector_sees_only_the_accepted_finals(self):
        ad = _FakeAdapter({"agg1": True, "agg2": False})
        sel = S.run_selection("t", 2, "agg", {"agg1": _rv("agg1"), "agg2": _rv("agg2")}, adapter=ad,
                              prop=None, work_dir=self.work, pool_kind="finals")
        self.assertEqual(self.calls, [("trivial", ["agg1"])])
        self.assertEqual(sel.chosen_label, "agg1")
        self.assertIn("1 of 2 finals were ACCEPTED", sel.why)
        self.assertIn("agg2", sel.why)

        self.calls.clear()
        ad = _FakeAdapter({"agg1": True, "agg2": True, "agg3": False})
        sel = S.run_selection("t", 3, "agg", {l: _rv(l) for l in ("agg1", "agg2", "agg3")}, adapter=ad,
                              prop=None, work_dir=self.work, pool_kind="finals")
        self.assertEqual(self.calls, [("run", ["agg1", "agg2"], "finals")])
        self.assertTrue(sel.why.endswith("the selector's reasoning"))

    def test_no_accepted_final_keeps_the_base_harness(self):
        sel = S.run_selection("t", 2, "agg", {"agg1": _rv("agg1"), "agg2": _rv("agg2")},
                              adapter=_FakeAdapter({"agg1": False, "agg2": False}), prop=None,
                              work_dir=self.work, pool_kind="finals")
        self.assertEqual(self.calls, [])
        self.assertEqual(sel.chosen_label, "base")

    def test_all_accepted_or_all_unknown_pass_through(self):
        for rulings in ({"agg1": True, "agg2": True}, {"agg1": None, "agg2": None}):
            self.calls.clear()
            sel = S.run_selection("t", 2, "agg", {"agg1": _rv("agg1"), "agg2": _rv("agg2")},
                                  adapter=_FakeAdapter(rulings), prop=None, work_dir=self.work,
                                  pool_kind="finals")
            self.assertEqual(self.calls, [("run", ["agg1", "agg2"], "finals")])
            self.assertEqual(sel.why, "the selector's reasoning")

    def test_mixed_pool_is_never_filtered(self):
        sel = S.run_selection("t", 1, "agg", {"agg1": _rv("agg1"), "base1": _rv("base1")},
                              adapter=_FakeAdapter({"agg1": False, "base1": True}), prop=None,
                              work_dir=self.work, pool_kind="mixed")
        self.assertEqual(self.calls, [("run", ["agg1", "base1"], "mixed")])

    def test_guard_is_idempotent(self):
        first = S.run_selection
        V.install_selection_guard()
        self.assertIs(S.run_selection, first)

    def test_adoption_gate_runs_only_for_an_accepted_final(self):
        anchors = [{"task_id": "old", "task": "t", "base_accepted": True}]
        ad = _FakeAdapter({"agg1": True}, anchors=anchors, gate=(False, "adoption gate: x: candidate REJECTED, base ACCEPTED -- rejected, it broke x"))
        sel = S.trivial_selection("t", 1, "agg", {"agg1": _rv("agg1")}, adapter=ad, work_dir=self.work)
        self.assertEqual(ad.gated, ["agg1"])
        self.assertEqual(sel.chosen_label, "base")
        self.assertIn("failed the adoption gate", sel.why)
        self.assertIn("it broke x", sel.why)

        ad = _FakeAdapter({"agg1": True}, anchors=anchors)
        sel = S.trivial_selection("t", 1, "agg", {"agg1": _rv("agg1")}, adapter=ad, work_dir=self.work)
        self.assertEqual(sel.chosen_label, "agg1")
        self.assertIn("adoption gate: ok", sel.why)

        # A rejected final never reaches the gate, and without anchors there is none to run.
        ad = _FakeAdapter({"agg1": False}, anchors=anchors)
        S.trivial_selection("t", 1, "agg", {"agg1": _rv("agg1")}, adapter=ad, work_dir=self.work)
        ad2 = _FakeAdapter({"agg1": True})
        S.trivial_selection("t", 1, "agg", {"agg1": _rv("agg1")}, adapter=ad2, work_dir=self.work)
        self.assertEqual((ad.gated, ad2.gated), ([], []))

    def test_adoption_gate_applies_to_a_selected_final_too(self):
        ad = _FakeAdapter({"agg1": True, "agg2": False}, anchors=[{"task_id": "old", "task": "t", "base_accepted": True}],
                          gate=(False, "adoption gate: old: candidate REJECTED, base ACCEPTED -- rejected, it broke old"))
        sel = S.run_selection("t", 2, "agg", {"agg1": _rv("agg1"), "agg2": _rv("agg2")}, adapter=ad,
                              prop=None, work_dir=self.work, pool_kind="finals")
        self.assertEqual(sel.chosen_label, "base")
        self.assertIn("failed the adoption gate", sel.why)


class TestAdapter(unittest.TestCase):
    def setUp(self):
        self.tmp = _tmp(self, "h2-test-adapter-")
        self.grader = self.tmp / "grader.py"
        self.grader.write_text(GRADER, encoding="utf-8")

    def _adapter(self, **kw) -> DshTaskAdapter:
        base = dict(runs_root=self.tmp / "runs", task_text="do it", task_id="t1", verify_timeout=30)
        base.update(kw)
        return DshTaskAdapter(**base)

    def _run(self, adapter: DshTaskAdapter, label: str, answer: str | None) -> Path:
        rd = adapter.root / "executions" / "task-dsh-agg1" / "t1" / label
        (rd / "workspace").mkdir(parents=True)
        if answer is not None:
            (rd / "workspace" / "answer.md").write_text(answer, encoding="utf-8")
        (rd / "stream.jsonl").write_text(
            json.dumps({"type": "text", "text": "done"}) + "\n"
            + json.dumps({"type": "final", "text": "done"}) + "\n", encoding="utf-8")
        (rd / "done.json").write_text(json.dumps({"ok": True}), encoding="utf-8")
        return rd

    def test_rejected_and_accepted_rollouts(self):
        ad = self._adapter(verifier=str(self.grader))
        bad = self._run(ad, "base1", "not the end")
        self.assertIs(ad.verification(bad)["passed"], False)
        self.assertEqual(ad.verification(bad)["failed"], ["ends_with_OK"])
        self.assertEqual(json.loads((bad / V.RECORD).read_text(encoding="utf-8"))["failed"], ["ends_with_OK"])
        self.assertTrue(ad.trajectory(bad, obs_trunc=1000).startswith("[VERIFICATION] REJECTED"))
        traj = ad.trajectory(bad, obs_trunc=1000)
        self.assertIn("[VERIFICATION] failed checks: ends_with_OK\n", traj)
        self.assertTrue(traj.endswith("below.\n[VERIFICATION] note: last word: end\n\n[ASSISTANT] done"))
        self.assertEqual(traj.count("[VERIFICATION]"), 4)
        score = ad.score(bad, "t1")
        self.assertEqual((score["n_passed"], score["n_criteria"], score["all_pass"]), (0, 1, False))

        good = self._run(ad, "base2", "all OK")
        self.assertIs(ad.verification(good)["passed"], True)
        self.assertTrue(ad.trajectory(good, obs_trunc=1000).startswith("[VERIFICATION] ACCEPTED"))
        self.assertTrue(ad.score(good, "t1")["all_pass"])
        self.assertEqual(ad.verification_table("t1"), {"base1": {"passed": False, "failed": ["ends_with_OK"]},
                                                      "base2": {"passed": True, "failed": []}})
        self.assertEqual([b[1] for b in ad.base_run_dirs("t1")], ["task-dsh-agg1/t1/base1", "task-dsh-agg1/t1/base2"])

    def test_record_is_cached_not_recomputed(self):
        ad = self._adapter(verifier=str(self.grader))
        rd = self._run(ad, "base1", "OK")
        first = ad._verify(rd)
        (rd / "workspace" / "answer.md").write_text("changed", encoding="utf-8")
        self.assertEqual(ad._verify(rd), first)
        self.assertIs(ad.verification(rd)["passed"], True)

    def test_a_changed_grader_rules_again_instead_of_serving_the_past(self):
        ad = self._adapter(verifier=str(self.grader))
        rd = self._run(ad, "base1", "OK")
        self.assertIs(ad.verification(rd)["passed"], True)
        self.grader.write_text(GRADER.replace("ok = text.endswith(\"OK\")", "ok = False"), encoding="utf-8")
        later = self._adapter(verifier=str(self.grader))  # a resumed run: a fresh adapter
        rec = later.verification(rd)
        self.assertIs(rec["passed"], False)
        self.assertEqual(rec["verifier_sha1"], later._verifier_sha1)
        self.assertNotEqual(rec["verifier_sha1"], ad._verifier_sha1)

    def test_crashing_and_hanging_verifiers_are_unknown_never_a_fail(self):
        self.grader.write_text("def grade(ws):\n    raise RuntimeError('grader broke')\n", encoding="utf-8")
        ad = self._adapter(verifier=str(self.grader))
        rd = self._run(ad, "base1", "OK")
        rec = ad.verification(rd)
        self.assertIsNone(rec["passed"])
        self.assertIn("grader broke", rec["error"])
        self.assertIsNone(ad.score(rd, "t1"))
        self.assertTrue(ad.trajectory(rd, obs_trunc=1000).startswith("[VERIFICATION] UNKNOWN"))

        self.grader.write_text("import time\ndef grade(ws):\n    time.sleep(60)\n", encoding="utf-8")
        ad = self._adapter(verifier=str(self.grader), verify_timeout=2)
        rd2 = self._run(ad, "base2", "OK")
        t0 = time.time()
        rec = ad.verification(rd2)
        self.assertLess(time.time() - t0, 20)
        self.assertIsNone(rec["passed"])
        self.assertIn("Timeout", rec["error"])

    def test_harness_may_not_name_the_verifier(self):
        ad = self._adapter(verifier=str(self.grader))
        clean = {"AGENTS.md": "Work carefully.\n"}
        ad.validate_tree(clean)
        for body in (f"see {self.grader}", f"see {self.grader.as_posix()}", "read grader.py first"):
            with self.assertRaises(ValueError, msg=body):
                ad.validate_tree({"AGENTS.md": f"Work carefully. {body}\n"})
        ad.validate_tree({"AGENTS.md": "a grader will run the program later\n"})  # the word alone is fine
        self._adapter().validate_tree({"AGENTS.md": f"see {self.grader}\n"})  # no verifier, no rule

    def test_without_a_verifier_the_adapter_is_unchanged(self):
        ad = self._adapter()
        rd = self._run(ad, "base1", "OK")
        self.assertEqual(ad.verification(rd), {})
        self.assertFalse((rd / V.RECORD).exists())
        self.assertTrue(ad.trajectory(rd, obs_trunc=1000).startswith("[ASSISTANT]"))
        self.assertIsNone(ad.score(rd, "t1"))

    def test_a_base_rollout_runs_with_the_base_harness(self):
        from unittest import mock

        import harness2_dsh.adapter as A

        ad = self._adapter(base_agents="Be careful.\n")
        fake_stream = json.dumps({"type": "final", "text": "done"}) + "\n"
        with mock.patch.object(A, "find_dsh_cli", lambda explicit=None: "fake-dsh"), \
             mock.patch.object(A, "_run_bounded", lambda cmd, cwd, env, wall: (fake_stream, "", 0)):
            rd = ad.execute("t1", None, "task-dsh-agg1/t1/base1")
            ws = rd / "workspace"
            self.assertEqual((ws / "AGENTS.md").read_text(encoding="utf-8"), "Be careful.\n")
            self.assertEqual((ws / "TASK.md").read_text(encoding="utf-8"), "do it")
            # The harness files are not deliverables.
            self.assertEqual(json.loads((rd / "deliverables.json").read_text(encoding="utf-8"))["changed"], [])

    def test_adapters_built_together_over_a_shared_root_keep_their_own_base_harness(self):
        from concurrent.futures import ThreadPoolExecutor

        root = self.tmp / "shared"
        texts = [f"Base number {i}.\n" for i in range(4)]

        def build(i: int) -> DshTaskAdapter:
            return self._adapter(runs_root=root, base_agents=texts[i % len(texts)])

        with ThreadPoolExecutor(max_workers=16) as pool:
            adapters = list(pool.map(build, range(64)))
        # Every adapter reads its own text back, whole, and one text lives under one directory.
        by_text: dict[str, set] = {}
        for ad in adapters:
            self.assertEqual((ad.base_harness() / "AGENTS.md").read_text(encoding="utf-8"), ad.base_agents_text)
            by_text.setdefault(ad.base_agents_text, set()).add(ad.base_harness())
        self.assertEqual((len(by_text), [len(v) for v in by_text.values()]), (len(texts), [1] * len(texts)))
        # An adapter built later with the same text reuses that directory; another text gets its own.
        self.assertEqual(build(5).base_harness(), adapters[5].base_harness())
        self.assertNotEqual(adapters[5].base_harness(), adapters[0].base_harness())
        self.assertEqual([p for p in (root / "base").iterdir() if not p.is_dir()], [])  # no temp file left behind

    def test_regression_gate_counts_only_confirmed_regressions(self):
        from unittest import mock

        def anchors_with(passes: dict) -> list[dict]:
            return [{"task_id": f"a{i}", "task": "t", "base_accepted": True, "base_passes": passes.get(i, 1)}
                    for i in (3, 4)]

        def gate(anchors, script, **kw):
            """Run the gate over ``anchors``; the i-th ruling of a kind on a task comes from ``script``."""
            ad = self._adapter(anchors=anchors, anchor_limit=2, anchor_min_passes=3, **kw)
            asked: list = []

            def ruling(anchor, harness_dir, tag):
                kind = "cand" if harness_dir else "base"
                n = asked.count((anchor["task_id"], kind)) + 1
                asked.append((anchor["task_id"], kind))
                return script[(anchor["task_id"], kind, n)]

            with mock.patch.object(DshTaskAdapter, "_anchor_ruling", lambda self, a, h, tag: ruling(a, h, tag)):
                return (*ad.regression_gate(Path("cand")), asked)

        # Anchors the base passed repeatedly are the ones that gate; one pass is not enough.
        ok, why, asked = gate(anchors_with({4: 3}), {("a4", "cand", 1): True})
        self.assertEqual((ok, asked), (True, [("a4", "cand")]))
        self.assertEqual(why, "adoption gate: a4: candidate ACCEPTED")

        # A failure that does not repeat is the task's own noise, not a regression.
        ok, why, asked = gate(anchors_with({4: 3}), {("a4", "cand", 1): False, ("a4", "cand", 2): True})
        self.assertTrue(ok)
        self.assertEqual(why, "adoption gate: a4: candidate REJECTED, candidate again ACCEPTED")
        self.assertNotIn(("a4", "base"), asked)  # no base rollout is spent on it

        # The candidate fails twice while the base passes twice: a regression.
        ok, why, asked = gate(anchors_with({4: 3}), {("a4", "cand", 1): False, ("a4", "cand", 2): False,
                                                     ("a4", "base", 1): True, ("a4", "base", 2): True})
        self.assertFalse(ok)
        self.assertIn("a4: candidate REJECTED, candidate again REJECTED, base ACCEPTED, base again ACCEPTED", why)
        self.assertIn("it broke a4", why)
        self.assertEqual(asked, [("a4", "cand"), ("a4", "cand"), ("a4", "base"), ("a4", "base")])

        # The base fails the anchor too: an anchor that is not the base's to lose, so no proof.
        ok, _why, asked = gate(anchors_with({4: 3}), {("a4", "cand", 1): False, ("a4", "cand", 2): False, ("a4", "base", 1): False})
        self.assertTrue(ok)
        self.assertEqual(asked.count(("a4", "base")), 1)

        # An unknown first ruling is completed by a real one; two real failures still count.
        ok, why, _asked = gate(anchors_with({4: 3}), {("a4", "cand", 1): None, ("a4", "cand", 2): False,
                                                     ("a4", "base", 1): True, ("a4", "base", 2): True})
        self.assertFalse(ok)
        self.assertIn("candidate UNKNOWN, candidate again REJECTED", why)

        # Without a reliably passed anchor, every accepted one is used and the note says so.
        ok, why, asked = gate(anchors_with({}), {("a3", "cand", 1): True, ("a4", "cand", 1): True})
        self.assertTrue(ok)
        self.assertEqual(asked, [("a3", "cand"), ("a4", "cand")])
        self.assertIn("no anchor the base passed repeatedly", why)

        self.assertEqual(
            self._adapter(anchors=[{"task_id": "a1", "task": "t"}]).regression_gate(Path("cand")),
            (True, "adoption gate: no earlier task with an accepted base rollout"),
        )

        # With tags, what few anchors exercise comes first; without them, the latest are taken.
        import harness2_dsh.adapter as A

        pool = [{"task_id": f"a{i}", "task": "t", "base_accepted": True, "base_passes": 3,
                 "tags": ["end_checker", "multiple_sections:SECTION" if i == 2 else "multiple_sections:Section"]}
                for i in range(1, 8)]
        self.assertEqual([a["task_id"] for a in A._pick_anchors(pool, 3)], ["a2", "a7", "a6"])  # a2 is the only SECTION anchor
        self.assertEqual([a["task_id"] for a in A._pick_anchors([{k: v for k, v in a.items() if k != "tags"} for a in pool], 2)],
                         ["a6", "a7"])  # no tags: the latest two, oldest first, as before
        self.assertEqual(len(A._pick_anchors(pool, 0)), 7)

    def test_anchors_load_from_a_list_or_a_file(self):
        from harness2_dsh.cli import _load_anchors

        one = [{"task_id": "a", "task": "t", "base_accepted": True}]
        self.assertEqual(_load_anchors(one), one)
        self.assertEqual(_load_anchors(None), [])
        f = self.tmp / "anchors.json"
        f.write_text(json.dumps({"anchors": one}), encoding="utf-8")
        self.assertEqual(_load_anchors(str(f)), one)
        with self.assertRaises(ValueError):
            _load_anchors([{"task_id": "a"}])
        with self.assertRaises(ValueError):
            _load_anchors("nonsense")

    def test_bad_verifier_path_is_rejected(self):
        with self.assertRaises(ValueError):
            self._adapter(verifier=str(self.tmp / "missing.py"))


class TestUpstreamPromptsStillBlind(unittest.TestCase):
    def test_original_withheld_section_is_what_the_rewrite_targets(self):
        for text in (P.ANSWER_FREE, P.ANSWER_FREE_SELECT):
            self.assertTrue(V._WITHHELD.search(text))
            self.assertEqual(len(V._WITHHELD.findall(text)), 1)

    def test_the_mission_forbids_rules_that_copy_this_task_s_values(self):
        rows = [{"label": "base1", "where": "base", "state": "REJECTED", "failed": ["multiple_sections"]}]
        text = V._results_section(rows, "")
        self.assertIn("never this task's own values", text)
        self.assertIn("`Section` or `SECTION`", text)


if __name__ == "__main__":
    unittest.main()
