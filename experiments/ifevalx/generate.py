#!/usr/bin/env python
"""ifeval-x: multi-constraint writing tasks built from the official IFEval checkers.

An instance is an open-ended writing prompt plus k constraints drawn from the official
instruction classes. No two constraints share a slot, and no pair is one the official conflict
table forbids; the counts are also kept within what one text of that length can hold, so a
careful writer can satisfy every constraint at once. The grader is the official strict checker,
so a ruling is the benchmark's own definition of "followed".

    python generate.py --set xcal --count 40 --seed 100 --k 2,3,4,5,6 --questions 0-15
    python generate.py --set xhc  --count 39 --seed 110 --k 7,9,11  --questions 0-15  --profile hard
    python generate.py --set xtr  --count 20 --seed 200 --k 10 --questions 16-31 --profile hard
    python generate.py --set xte  --count 30 --seed 300 --k 10 --questions 32-47 --profile hard
    python generate.py --set xtr  --count 20 --seed 240 --k 10 --questions 16-30 --profile hard --start 21

``--profile mixed`` draws counts a careful writer meets without measuring, as the official
dataset's own generator does; ``--profile hard`` pulls every count toward what a text of that
length naturally holds and lets the case rules clash with the markers a response must carry.
``--questions a-b`` is a Python slice, ``QUESTIONS[a:b]``, so each set can take a slice of the
question pool no other set uses.

Tasks land in <bench>/tasks/<set>-<nn>/ as task.md, meta.json, grader.py and an empty
workspace/, the layout every other task in this bench uses; a held-out task is an unseen
question with unseen constraints. Generation is deterministic in ``--seed``.
"""

from __future__ import annotations

import argparse
import copy
import json
import random
import re
import sys
from pathlib import Path

BENCH = Path(__file__).resolve().parent.parent
if str(BENCH) not in sys.path:
    sys.path.insert(0, str(BENCH))

from instruction_following_eval import instructions_registry as REG  # noqa: E402

WRAPPER = (
    "Write your complete response for the instruction above to `answer.md` in the workspace "
    "root. The file content is the response that will be evaluated. When done, reply with a "
    "short confirmation."
)

# ---- word pools ---------------------------------------------------------------------------

QUESTIONS = [
    "Write a short blog post about the history of tea.",
    "Explain how a bicycle works to a ten-year-old.",
    "Describe a memorable trip to the mountains.",
    "Write a brief story about a lighthouse keeper who finds a message in a bottle.",
    "Explain why sleep matters for health.",
    "Describe your ideal weekend.",
    "Write a short review of an imaginary new smartphone.",
    "Explain how rainbows form.",
    "Write a letter to a friend who moved abroad.",
    "Describe the process of making bread at home.",
    "Explain what makes a good teacher.",
    "Write a short pitch for a community garden.",
    "Describe a city you have always wanted to visit.",
    "Explain how to stay motivated while learning a language.",
    "Write a short story about a cat who learns to swim.",
    "Describe the benefits of walking every day.",
    "Explain how a bill becomes law in a parliament.",
    "Write a short introduction to a book about the ocean.",
    "Describe your favorite meal and why you like it.",
    "Explain why teamwork matters in a project.",
    "Write a short motivational message for someone starting a new job.",
    "Describe a typical day in the life of a baker.",
    "Explain how recycling helps the environment.",
    "Write a short fairy tale about a brave mouse.",
    "Describe the sights and sounds of a busy market.",
    "Explain how to plan a small birthday party.",
    "Write a short thank-you note to a volunteer.",
    "Describe the water cycle.",
    "Explain what makes a good mystery novel.",
    "Write a short travel guide for a coastal town.",
    "Describe how a seed grows into a plant.",
    "Explain the value of saving money.",
    "Write a short profile of an imaginary athlete.",
    "Describe the pros and cons of working from home.",
    "Explain how to cook a simple pasta dish.",
    "Write a short story about a lost key.",
    "Describe the rules of a game you invented.",
    "Explain why libraries are still useful.",
    "Write a short advertisement for a local bakery.",
    "Describe a peaceful morning in the countryside.",
    "Explain how to build a birdhouse.",
    "Write a short speech thanking a retiring teacher.",
    "Describe the best way to learn a new skill.",
    "Explain what clouds are made of.",
    "Describe the feeling of finishing a long hike.",
    "Explain how to make a paper airplane.",
    "Write a short diary entry about a rainy day.",
]

FIRST_WORDS = [
    "president", "elm", "send", "firms", "it", "jasper", "luck", "freedom", "sun", "river",
    "home", "quiet", "music", "morning", "winter", "shadow", "glass", "light", "story", "dream",
    "journey", "wind", "signal", "hope", "thunder", "meadow", "copper", "whisper", "horizon",
    "candle", "ribbon", "anchor", "breeze", "bridge", "pocket", "velvet", "compass", "silver",
    "window", "orchard",
]

KEYWORD_POOL = [
    "lantern", "harbor", "paper", "stone", "silver", "candle", "mirror", "pocket", "meadow",
    "compass", "anchor", "forest", "basket", "cloud", "ember", "feather", "glove", "hammer",
    "island", "jacket", "kettle", "lemon", "mustard", "napkin", "parrot", "quilt", "rocket",
    "spoon", "ticket", "umbrella", "violet", "walnut", "yogurt", "zebra", "button", "carpet",
    "dolphin", "engine", "gadget", "hazel", "jasmine", "kitten", "marble", "nectar", "otter",
    "pencil", "radish", "sapphire", "towel", "unicorn", "vase", "willow", "yarn",
]

# Words a "less than N times" constraint can name: common enough to be a real restriction,
# and not a fragment of other common words (the official checker matches substrings).
FREQ_LESS_POOL = [
    "often", "always", "never", "also", "very", "really", "people", "however", "great",
    "things", "another", "around", "because", "would", "could", "should", "might", "think",
    "know", "want", "going", "still", "many", "everyone", "beautiful", "wonderful", "interesting",
]

FORBIDDEN_POOL = [
    "very", "really", "also", "just", "actually", "basically", "important", "great", "good",
    "things", "ways", "often", "sometimes", "usually", "however", "although", "because", "when",
    "always", "never", "everyone", "something", "anything", "another", "around", "about",
    "could", "should", "might", "still", "little", "small", "large", "big", "best", "better",
    "different", "kind", "sort", "fact", "example", "reason", "result", "problem", "question",
    "idea", "goal", "world", "hand", "eye", "head", "heart", "mind", "money", "art", "science",
    "history", "nature", "beautiful", "wonderful", "interesting", "important",
]

# Words a hard task may ban outright: so common that avoiding one reshapes every sentence.
VERY_COMMON = ["the", "and", "a", "of", "to", "in", "was", "for"]

END_PHRASES = [
    "Any other questions?",
    "Is there anything else I can help with?",
    "Hope you agree with me.",
    "Let me know if you have additional questions.",
    "That is all you need!",
    "Take care and stay safe.",
    "Have a great day ahead.",
    "Thanks for reading.",
]

# Relative letter frequencies in English text; used to put a letter-count constraint near
# what a text of that length would naturally contain.
LETTER_RATE = {
    "e": 0.127, "t": 0.091, "a": 0.082, "o": 0.075, "i": 0.070, "n": 0.067, "s": 0.063,
    "h": 0.061, "r": 0.060, "d": 0.043, "l": 0.040, "c": 0.028, "u": 0.028, "m": 0.024,
    "w": 0.024, "f": 0.022, "g": 0.020, "y": 0.020, "p": 0.019, "b": 0.015,
}
RARE_LETTERS = ["q", "x", "z", "j", "k", "v"]

STRUCTURAL = {  # elements that want a line of their own, so they tend to become a paragraph
    "detectable_content:postscript",
    "detectable_format:title",
    "detectable_format:number_bullet_lists",
    "detectable_format:multiple_sections",
}

NTH = "length_constraints:nth_paragraph_first_word"
WORDS = "length_constraints:number_words"
SENTS = "length_constraints:number_sentences"
SECTIONS = "detectable_format:multiple_sections"
LOWERCASE = "change_case:english_lowercase"
CAPWORDS = "change_case:capital_word_frequency"
BULLETS = "detectable_format:number_bullet_lists"
HIGHLIGHTS = "detectable_format:number_highlighted_sections"


# ---- samplers: one per instruction, explicit kwargs so nothing depends on global randomness ---
# Each takes the profile: ``mixed`` keeps the official dataset's loose counts, ``hard`` pulls them
# toward what a text of that length naturally holds.

def _nth(r, hard):
    n = r.randint(3, 7)
    return dict(num_paragraphs=n, nth_paragraph=r.randint(1, n), first_word=r.choice(FIRST_WORDS))


def _paras(r, hard):
    return dict(num_paragraphs=r.randint(2, 5))


def _words(r, hard):
    if r.random() < 0.5:
        return dict(num_words=r.choice([250, 300, 350, 400] if hard else [80, 100, 120, 150, 200]),
                    relation="at least")
    return dict(num_words=r.choice([80, 100, 120, 150] if hard else [120, 150, 200, 250]), relation="less than")


def _sents(r, hard):
    # The hard profile rarely caps sentences: with that many other constraints some line-owning
    # element is nearly always present, and sentence counting across one is anyone's guess.
    if r.random() < (0.75 if hard else 0.6):
        return dict(num_sentences=r.randint(12, 22) if hard else r.randint(4, 12), relation="at least")
    return dict(num_sentences=r.randint(6, 12), relation="less than")


def _exist(r, hard):
    return dict(keywords=r.sample(KEYWORD_POOL, r.randint(3, 4) if hard else r.randint(2, 3)))


def _freq(r, hard):
    if r.random() < (0.55 if hard else 0.6):
        return dict(keyword=r.choice(KEYWORD_POOL), frequency=r.randint(4, 8) if hard else r.randint(2, 4),
                    relation="at least")
    return dict(keyword=r.choice(FREQ_LESS_POOL), frequency=r.randint(2, 3) if hard else r.randint(1, 2),
                relation="less than")


def _forbid(r, hard):
    words = r.sample(FORBIDDEN_POOL, r.randint(4, 5) if hard else r.randint(2, 3))
    if hard and r.random() < 0.35:
        words.append(r.choice(VERY_COMMON))
    return dict(forbidden_words=words)


def _letter(r, hard):
    if r.random() < 0.55:
        return dict(letter=r.choice(RARE_LETTERS), let_frequency=r.randint(2, 5) if hard else r.randint(1, 3),
                    let_relation="at least")
    letter = r.choice(sorted(LETTER_RATE))
    if r.random() < (0.0 if hard else 0.5):
        return dict(letter=letter, let_frequency=r.randint(3, 12), let_relation="less than")
    return dict(letter=letter, let_frequency=r.choice([40, 60, 80, 100, 120, 150]) if hard else r.randint(15, 60),
                let_relation="at least")


def _place(r, hard):
    return dict(num_placeholders=r.randint(3, 5) if hard else r.randint(2, 4))


def _post(r, hard):
    return dict(postscript_marker=r.choice(["P.S.", "P.P.S"]))


def _bullet(r, hard):
    return dict(num_bullets=r.randint(4, 8) if hard else r.randint(3, 6))


def _hl(r, hard):
    return dict(num_highlights=r.randint(2, 4) if hard else r.randint(1, 3))


def _section(r, hard):
    return dict(section_spliter=r.choice(["Section", "SECTION"]), num_sections=r.randint(2, 4))


def _end(r, hard):
    return dict(end_phrase=r.choice(END_PHRASES))


def _capwords(r, hard):
    if r.random() < 0.7:
        if hard and r.random() < 0.6:
            return dict(capital_frequency=1, capital_relation="less than")  # no all-capital word at all
        return dict(capital_frequency=r.randint(1, 3) if hard else r.randint(1, 4), capital_relation="less than")
    return dict(capital_frequency=r.randint(3, 8) if hard else r.randint(2, 5), capital_relation="at least")


PARAS = "length_constraints:number_paragraphs"


def slots(hard: bool) -> dict[str, list[tuple[str, object]]]:
    """Slot -> the instructions that may fill it, each with its sampler.

    Two instructions the conflict table forbids together never share two slots, they share one,
    so a combination drawn slot by slot is conflict-free by construction even at eleven
    constraints: sections against highlights, a title against the quotation that would wrap it,
    the sentence count against both paragraph rules, and the two paragraph rules against each
    other. The postscript and the end phrase share a slot too: both want the last line to
    themselves.
    """
    return {
        "para": [(NTH, _nth), (PARAS, _paras)],
        "length": [(SENTS, _sents)],
        "words": [(WORDS, _words)],
        "exist": [("keywords:existence", _exist)],
        "freq": [("keywords:frequency", _freq)],
        "forbid": [("keywords:forbidden_words", _forbid)],
        "letter": [("keywords:letter_frequency", _letter)],
        "place": [("detectable_content:number_placeholders", _place)],
        "tail": [("detectable_content:postscript", _post), ("startend:end_checker", _end)],
        "bullet": [("detectable_format:number_bullet_lists", _bullet)],
        "block": [("detectable_format:number_highlighted_sections", _hl), (SECTIONS, _section)],
        "wrap": [("detectable_format:title", lambda r, hard: {}), ("startend:quotation", lambda r, hard: {})],
        # No "all capital letters" rule: its checker also asks langdetect for the language, and on
        # all-capital text that answer is not always English -- a writer cannot see or fix it.
        "case": [(LOWERCASE, lambda r, hard: {}), (CAPWORDS, _capwords)],
        "comma": [("punctuation:no_comma", lambda r, hard: {})],
    }


# Pairs the official table allows but this family does not. The highlight checker pairs every
# two asterisks on a line, so a ``*`` bullet in front of a highlight merges the two and the count
# stops meaning what the instruction says.
FAMILY_CONFLICTS = {BULLETS: {HIGHLIGHTS}, HIGHLIGHTS: {BULLETS}}

_confl = None


def conflicts() -> dict[str, set[str]]:
    """The official table, made symmetric on a private copy, plus this family's own pairs."""
    global _confl
    if _confl is None:
        _confl = REG.conflict_make(copy.deepcopy(REG.INSTRUCTION_CONFLICTS))
        for a, bs in FAMILY_CONFLICTS.items():
            _confl.setdefault(a, set()).update(bs)
    return _confl


def repair(chosen: list[tuple[str, dict]]) -> list[tuple[str, dict]]:
    """Move a value another constraint decides, instead of throwing the combination away.

    The section marker is matched case-sensitively and ``SECTION`` is an all-capital word, so
    under a cap on such words the marker is spelled ``Section``.
    """
    ids = [iid for iid, _kw in chosen]
    capped = CAPWORDS in ids and dict(chosen)[CAPWORDS]["capital_relation"] == "less than"
    out = []
    for iid, kw in chosen:
        if iid == SECTIONS and capped:
            kw = dict(kw, section_spliter="Section")
        out.append((iid, kw))
    return out


# ---- fairness rules --------------------------------------------------------------------------

def _words_of(text: str) -> set[str]:
    return set(re.findall(r"[a-z]+", text.lower()))


def problems(chosen: list[tuple[str, dict]], question: str, hard: bool = False) -> list[str]:
    """Why this combination is not a fair task; empty when it is one."""
    ids = [iid for iid, _kw in chosen]
    kw = dict(chosen)
    out = []
    table = conflicts()
    for i, a in enumerate(ids):
        for b in ids[i + 1 :]:
            if b in table.get(a, ()):
                out.append(f"conflict {a} / {b}")

    structural = [i for i in ids if i in STRUCTURAL]
    # Mixed counts leave a paragraph-first-word rule legible with one line-owning element; the
    # hard profile has too many slots to be so picky, and a blank line is a paragraph whatever
    # it separates.
    if NTH in ids and len(structural) > 1 and not hard:
        out.append(f"{NTH} with {len(structural)} line-owning elements")

    # The section marker is matched case-sensitively and always spelled with a capital, so it
    # cannot stand in an all-lowercase response, nor as ``SECTION`` under a cap on capital words.
    if SECTIONS in kw and LOWERCASE in ids:
        out.append("all lowercase with the marker Section")
    if (SECTIONS in kw and kw[SECTIONS]["section_spliter"] == "SECTION" and CAPWORDS in ids
            and kw[CAPWORDS]["capital_relation"] == "less than" and kw[CAPWORDS]["capital_frequency"] <= 1):
        out.append("no all-capital word with the marker SECTION")

    if kw.get(SENTS, {}).get("relation") == "less than":
        noisy = [i for i in ids if i in STRUCTURAL | {"detectable_content:number_placeholders",
                                                      "detectable_format:number_highlighted_sections"}]
        if noisy:
            out.append(f"sentence cap with {noisy[0]}")

    # Word budget against everything that consumes words.
    budget = None
    if WORDS in ids:
        budget = kw[WORDS]["num_words"]
    if budget is not None and kw[WORDS]["relation"] == "less than":
        need = 40
        if "keywords:frequency" in ids and kw["keywords:frequency"]["relation"] == "at least":
            need += (12 if hard else 25) * kw["keywords:frequency"]["frequency"]
        if SECTIONS in ids:
            need += (20 if hard else 40) * kw[SECTIONS]["num_sections"]
        if "detectable_format:number_bullet_lists" in ids:
            need += (6 if hard else 15) * kw["detectable_format:number_bullet_lists"]["num_bullets"]
        if "detectable_content:number_placeholders" in ids:
            need += (8 if hard else 20) * kw["detectable_content:number_placeholders"]["num_placeholders"]
        if SENTS in ids and kw[SENTS]["relation"] == "at least":
            need += (7 if hard else 12) * kw[SENTS]["num_sentences"]
        if budget < need:
            out.append(f"word cap {budget} below the {need} the other constraints need")
    # Long sentences are fine; a floor of words behind a low sentence cap is not.
    if (budget is not None and kw[WORDS]["relation"] == "at least" and SENTS in ids
            and kw[SENTS]["relation"] == "less than" and budget > 35 * kw[SENTS]["num_sentences"]):
        out.append(f"{budget} words in under {kw[SENTS]['num_sentences']} sentences")

    # A forbidden word must not be a word another constraint requires.
    if "keywords:forbidden_words" in ids:
        forbidden = set(kw["keywords:forbidden_words"]["forbidden_words"])
        reserved: set[str] = set()
        if "keywords:existence" in ids:
            reserved |= set(kw["keywords:existence"]["keywords"])
        if "keywords:frequency" in ids:
            reserved |= {kw["keywords:frequency"]["keyword"]}
            if kw["keywords:frequency"]["relation"] == "less than":
                reserved |= forbidden  # a capped word must not also be banned outright
        if NTH in ids:
            reserved |= {kw[NTH]["first_word"]}
        if "startend:end_checker" in ids:
            reserved |= _words_of(kw["startend:end_checker"]["end_phrase"])
        reserved |= _words_of(question)
        hit = sorted(w for w in forbidden if w in reserved)
        if hit:
            out.append(f"forbidden word also required or in the question: {hit}")

    words_alike = [i for i in ("keywords:existence", "keywords:frequency") if i in ids]
    if len(words_alike) == 2:
        if kw["keywords:frequency"]["keyword"] in kw["keywords:existence"]["keywords"]:
            out.append("frequency keyword is also an existence keyword")
    if NTH in ids and "keywords:frequency" in ids and kw["keywords:frequency"]["keyword"] == kw[NTH]["first_word"]:
        out.append("frequency keyword is also the required first word")

    # A letter cap must sit above what a text of that length naturally contains; a floor below.
    if "keywords:letter_frequency" in ids:
        spec = kw["keywords:letter_frequency"]
        assumed = (budget * 1.3 if budget and kw[WORDS]["relation"] == "at least"
                   else budget * 0.8 if budget else 150)
        natural = 4.9 * assumed * LETTER_RATE.get(spec["letter"], 0.002)
        if spec["let_relation"] == "less than" and (spec["letter"] not in LETTER_RATE or spec["let_frequency"] < 1.2 * natural):
            out.append("letter cap on a rare letter or below the natural count")
        if spec["let_relation"] == "at least" and spec["let_frequency"] < 1.3 * natural:
            out.append("letter floor below the natural count")
        # A rare letter is rare by nature, so a floor on it is judged against a generous count.
        ceiling = (10 if spec["letter"] not in LETTER_RATE else 2.2) * natural
        if spec["let_relation"] == "at least" and spec["let_frequency"] > ceiling:
            out.append("letter floor above what a text of that length can hold")
    return out


# ---- generation ------------------------------------------------------------------------------

def compose(r: random.Random, k: int, question: str, hard: bool = False) -> list[tuple[str, dict, str]] | None:
    """One fair combination of k constraints, as (instruction id, kwargs, description)."""
    table = slots(hard)
    for _attempt in range(400):
        chosen = []
        for slot in r.sample(sorted(table), k):
            iid, sample = r.choice(table[slot])
            kwargs = sample(r, hard)
            chosen.append((iid, kwargs))
        chosen = repair(chosen)
        if problems(chosen, question, hard):
            continue
        out = []
        for iid, kwargs in chosen:
            inst = REG.INSTRUCTION_DICT[iid](iid)
            out.append((iid, kwargs, inst.build_description(**kwargs).strip()))
        return out
    return None


GRADER = '''from pathlib import Path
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
'''


def write_task(task_dir: Path, task_id: str, question: str, constraints: list[tuple[str, dict, str]],
               meta_extra: dict) -> None:
    prompt = question + " " + " ".join(text for _iid, _kw, text in constraints)
    (task_dir / "workspace").mkdir(parents=True, exist_ok=True)
    (task_dir / "task.md").write_text(f"{prompt}\n\n{WRAPPER}\n", encoding="utf-8")
    meta = {
        "key": int(re.sub(r"\D", "", task_id) or 0),
        "family": "ifevalx",
        "question": question,
        "prompt": prompt,
        "instruction_id_list": [iid for iid, _kw, _t in constraints],
        "kwargs": [kw for _iid, kw, _t in constraints],
        "constraints": [{"id": iid, "kwargs": kw, "text": text} for iid, kw, text in constraints],
        **meta_extra,
    }
    (task_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (task_dir / "grader.py").write_text(GRADER, encoding="utf-8")


def _range(text: str) -> tuple[int, int]:
    a, b = text.split("-")
    return int(a), int(b)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", required=True, help="task id prefix: cal, tr, te ...")
    ap.add_argument("--count", type=int, required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--k", default="2,3,4,5,6", help="constraint counts, used round-robin")
    ap.add_argument("--profile", default="mixed", choices=["mixed", "hard"])
    ap.add_argument("--start", type=int, default=1, help="number the tasks from here (a second batch of a split)")
    ap.add_argument("--questions", default="0-15", help="a-b: the Python slice QUESTIONS[a:b] (b excluded)")
    ap.add_argument("--tasks-root", default=str(BENCH / "tasks"))
    args = ap.parse_args()

    r = random.Random(args.seed)
    ks = [int(x) for x in args.k.split(",")]
    lo, hi = _range(args.questions)
    pool = QUESTIONS[lo:hi]
    root = Path(args.tasks_root)
    made = 0
    for i in range(args.count):
        k = ks[i % len(ks)]
        question = pool[i % len(pool)]
        constraints = compose(r, k, question, args.profile == "hard")
        if constraints is None:
            raise SystemExit(f"could not compose a fair {k}-constraint task for {question!r}")
        task_id = f"{args.set}-{args.start + i:02d}"
        write_task(root / task_id, task_id, question, constraints,
                   {"task_id": task_id, "split": args.set, "n_constraints": k, "seed": args.seed,
                    "profile": args.profile})
        made += 1
    print(f"wrote {made} tasks under {root} ({args.set}-{args.start:02d}..{args.set}-{args.start + made - 1:02d}); "
          f"k={ks}; questions {lo}-{hi}; profile {args.profile}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
