from pathlib import Path
import json, sys

ROOT = Path(__file__).resolve().parent
BENCH = ROOT.parent.parent
if str(BENCH) not in sys.path:
    sys.path.insert(0, str(BENCH))

from instruction_following_eval import evaluation_lib as EL
import langdetect

langdetect.DetectorFactory.seed = 0  # the language checkers draw at random unless seeded


def grade(workspace: Path) -> dict:
    meta = json.loads((ROOT / "meta.json").read_text(encoding="utf-8"))
    ws = Path(workspace)
    ans = ws / "answer.md"
    text = meta.get("constraints") or []
    if not ans.is_file():
        return {"passed": False, "failed": ["answer.md exists in the workspace root"],
                "follow_instruction_list": [], "loose_follow_all": False, "notes": []}
    response = ans.read_text(encoding="utf-8", errors="replace")
    if not response.strip():
        return {"passed": False, "failed": ["answer.md is not empty"],
                "follow_instruction_list": [], "loose_follow_all": False, "notes": []}
    inp = EL.InputExample(key=meta["key"], instruction_id_list=meta["instruction_id_list"],
                          prompt=meta["prompt"], kwargs=meta["kwargs"])
    strict = EL.test_instruction_following_strict(inp, {inp.prompt: response})
    loose = EL.test_instruction_following_loose(inp, {inp.prompt: response})
    # A failed check is named by the constraint's own wording, on one line, so a reader knows
    # which rule broke.
    failed = [f"{c['id']}: {' '.join(c['text'].split())}"
              for c, ok in zip(text, strict.follow_instruction_list) if not ok]
    return {"passed": bool(strict.follow_all_instructions),
            "follow_instruction_list": strict.follow_instruction_list,
            "loose_follow_all": bool(loose.follow_all_instructions),
            "failed": failed, "notes": []}
