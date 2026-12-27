from pathlib import Path
import json, sys

ROOT = Path(__file__).resolve().parent
BENCH = ROOT.parent.parent
if str(BENCH) not in sys.path:
    sys.path.insert(0, str(BENCH))

from instruction_following_eval import evaluation_lib as EL

def grade(workspace: Path) -> dict:
    meta = json.loads((ROOT / "meta.json").read_text(encoding="utf-8"))
    ws = Path(workspace)
    ans = ws / "answer.md"
    if not ans.is_file():
        return {"passed": False, "error": "answer.md missing", "failed": ["answer.md exists"]}
    response = ans.read_text(encoding="utf-8", errors="replace")
    inp = EL.InputExample(key=meta["key"], instruction_id_list=meta["instruction_id_list"],
                          prompt=meta["prompt"], kwargs=meta["kwargs"])
    strict = EL.test_instruction_following_strict(inp, {inp.prompt: response})
    loose = EL.test_instruction_following_loose(inp, {inp.prompt: response})
    failed = [i for i, ok in zip(meta["instruction_id_list"], strict.follow_instruction_list) if not ok]
    return {"passed": bool(strict.follow_all_instructions),
            "follow_instruction_list": strict.follow_instruction_list,
            "loose_follow_all": loose.follow_all_instructions,
            "failed": failed}
