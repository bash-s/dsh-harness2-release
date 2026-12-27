#!/usr/bin/env python3
"""Check a written answer against the explicit text constraints in TASK.md.

Usage (from the workspace root):
    python .agents/skills/text-constraints/scripts/check_constraints.py [TASK.md] [answer.md]

Recognized constraint kinds (as usually phrased in this task family):
  * a title wrapped in double angular brackets
  * required keywords
  * forbidden keywords (checked as case-insensitive substrings)
  * no commas
  * at least N sentences
  * all lowercase / no capital letters
  * at least N words
  * an exact closing phrase (and nothing after it)
  * a word that must appear at least N times
  * at least N square-bracket placeholders
  * English wording (reported as MANUAL: not mechanically checkable)

Exit codes:
  0  every recognized constraint passed (manual notes do not fail the run)
  1  at least one recognized constraint failed
  2  missing/unreadable input, or a constraint-like sentence was not
     recognized; the printed UNPARSED sentence(s) must be checked by hand
"""

import re
import sys
from pathlib import Path

RECOGNIZERS = [
    r"double angular brackets",
    r"\binclude keywords\s*\[",
    r"do not include keywords\s*\[",
    r"refrain from.*commas?|no commas|without commas|avoid commas|do not use.*commas?|not use.*commas?",
    r"at least\s+\d+\s+sentences?",
    r"all lowercase|no capital letters|no uppercase",
    r"at least\s+\d+\s+words?",
    r"exact phrase|no other words should follow",
    r"the word\s+['\"]?[A-Za-z0-9_-]+['\"]?\s+(?:should|must)\s+appear\s+at\s+least\s+\d+\s+times?",
    r"at least\s+\d+\s+placeholders?",
    r"\bin english\b",
]

CONSTRAINT_HINT = re.compile(
    r"\b(?:must|should|include|exclude|forbid|forbidden|allowed|refrain|do not|"
    r"don't|never|only|without|contain|appear|start|begin|end with|finish|"
    r"lowercase|uppercase|capital|comma|sentence|word|placeholder|bracket|"
    r"title|exactly|avoid|at least|at most|no more than)\b|no other words",
    re.I,
)


def parse_keyword_list(raw):
    items = []
    for part in raw.split(","):
        item = part.strip().strip("'\"")
        if item:
            items.append(item.lower())
    return items


def extract_closing_phrase(text):
    m = re.search(r"exact phrase\s+(.+?)(?=\s*No other words should follow|\s*$)",
                  text, re.I | re.S)
    if not m:
        return None
    phrase = m.group(1).strip()
    if not re.search(r"No other words should follow", text, re.I):
        # No explicit guard sentence: stop at the first sentence boundary.
        mm = re.match(r"(.+?\.)\s+(?=[A-Z])", phrase + " ")
        if mm:
            phrase = mm.group(1).strip()
    return phrase


def normalize_phrase(phrase):
    phrase = phrase.strip()
    if phrase.endswith("."):
        phrase = re.sub(r"\.+$", ".", phrase)
    return phrase


def collect_constraints(task):
    c = {}
    if re.search(r"double angular brackets", task, re.I):
        c["title"] = True

    required, forbidden = [], []
    for m in re.finditer(r"(Do not include|Include)\s+keywords\s*\[(.*?)\]", task, re.I):
        kws = parse_keyword_list(m.group(2))
        if m.group(1).lower().startswith("do not"):
            forbidden.extend(kws)
        else:
            required.extend(kws)
    if required:
        c["required_keywords"] = required
    if forbidden:
        c["forbidden_keywords"] = forbidden

    if re.search(r"refrain from.*commas?|no commas|without commas|avoid commas|"
                 r"do not use.*commas?|not use.*commas?", task, re.I):
        c["no_commas"] = True

    m = re.search(r"at least\s+(\d+)\s+sentences?", task, re.I)
    if m:
        c["min_sentences"] = int(m.group(1))

    if re.search(r"all lowercase|no capital letters|no uppercase", task, re.I):
        c["lowercase"] = True

    m = re.search(r"at least\s+(\d+)\s+words?", task, re.I)
    if m:
        c["min_words"] = int(m.group(1))

    phrase = extract_closing_phrase(task)
    if phrase:
        c["closing_phrase"] = normalize_phrase(phrase)

    repeats = []
    for m in re.finditer(
            r"the word\s+['\"]?([A-Za-z0-9_-]+)['\"]?\s+(?:should|must)\s+appear\s+at\s+least\s+(\d+)\s+times?",
            task, re.I):
        repeats.append((m.group(1), int(m.group(2))))
    if repeats:
        c["word_repeats"] = repeats

    m = re.search(r"at least\s+(\d+)\s+placeholders?", task, re.I)
    if m:
        c["min_placeholders"] = int(m.group(1))

    if re.search(r"\bin english\b", task, re.I):
        c["english_manual"] = True

    return c


def unparsed_sentences(task):
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", task.strip()) if s.strip()]
    unparsed = []
    for sent in sentences:
        if any(re.search(p, sent, re.I) for p in RECOGNIZERS):
            continue
        if CONSTRAINT_HINT.search(sent):
            unparsed.append(sent)
    return unparsed


def whole_word_count(text, word):
    return len(re.findall(r"(?<![A-Za-z0-9])" + re.escape(word) + r"(?![A-Za-z0-9])",
                          text, re.I))


def run(task, answer):
    c = collect_constraints(task)
    rows = []

    def row(status, name, detail):
        rows.append((status, name, detail))

    if "title" in c:
        titles = re.findall(r"<<\s*([^<>]+?)\s*>>", answer)
        row("PASS" if titles else "FAIL", "title in <<...>>",
            "found: " + ", ".join("<<" + t + ">>" for t in titles) if titles
            else "no <<...>> title found")

    if "required_keywords" in c:
        missing = [kw for kw in c["required_keywords"] if whole_word_count(answer, kw) == 0]
        row("PASS" if not missing else "FAIL",
            "required keywords",
            "all present: " + ", ".join(c["required_keywords"]) if not missing
            else "missing or not whole-word: " + ", ".join(missing))

    if "forbidden_keywords" in c:
        low = answer.lower()
        hits = []
        for kw in c["forbidden_keywords"]:
            n = low.count(kw.lower())
            if n:
                hits.append("%s x%d" % (kw, n))
        row("PASS" if not hits else "FAIL",
            "forbidden keywords (case-insensitive substring)",
            "none of: " + ", ".join(c["forbidden_keywords"]) if not hits
            else "found: " + ", ".join(hits))

    if "no_commas" in c:
        n = answer.count(",")
        row("PASS" if n == 0 else "FAIL", "no commas",
            "0 commas" if n == 0 else "%d comma(s) found" % n)

    if "min_sentences" in c:
        parts = [s for s in re.split(r"[.!?]+", answer) if s.strip()]
        n = len(parts)
        need = c["min_sentences"]
        row("PASS" if n >= need else "FAIL", "at least %d sentences" % need,
            "found %d sentence-like segments" % n)

    if "lowercase" in c:
        uppers = sorted(set(ch for ch in answer if ch.isupper()))
        row("PASS" if not uppers else "FAIL", "all lowercase / no capitals",
            "no uppercase characters" if not uppers
            else "uppercase characters: " + "".join(uppers))

    if "min_words" in c:
        n = len(answer.split())
        need = c["min_words"]
        row("PASS" if n >= need else "FAIL", "at least %d words" % need,
            "found %d whitespace-separated tokens" % n)

    if "closing_phrase" in c:
        phrase = c["closing_phrase"]
        tail = answer.rstrip()
        if tail.lower().endswith(phrase.lower()):
            note = "ends with %r" % phrase.lower()
            if tail.endswith(phrase) and phrase != phrase.lower():
                note += " (exact case)"
            elif phrase != phrase.lower():
                note += " (lowercased to satisfy the all-lowercase rule)"
            row("PASS", "closing phrase (nothing after it)", note)
        else:
            row("FAIL", "closing phrase (nothing after it)",
                "does not end with %r; tail: %r" % (phrase.lower(), tail[-80:]))

    if "word_repeats" in c:
        for word, need in c["word_repeats"]:
            n = whole_word_count(answer, word)
            row("PASS" if n >= need else "FAIL",
                "word %r at least %d times" % (word, need),
                "found %d whole-word occurrence(s)" % n)

    if "min_placeholders" in c:
        blocks = re.findall(r"\[[^\[\]\n]+\]", answer)
        need = c["min_placeholders"]
        row("PASS" if len(blocks) >= need else "FAIL",
            "at least %d square-bracket placeholders" % need,
            "found %d: %s" % (len(blocks), " ".join(blocks)))

    if "english_manual" in c:
        row("MANUAL", "English wording",
            "cannot be checked mechanically; read the response for English wording")

    return c, rows


def main(argv):
    task_path = Path(argv[1]) if len(argv) > 1 else Path("TASK.md")
    answer_path = Path(argv[2]) if len(argv) > 2 else Path("answer.md")

    try:
        task = task_path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        print("ERROR: cannot read task file %s: %s" % (task_path, exc))
        return 2
    try:
        answer = answer_path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        print("ERROR: cannot read answer file %s: %s" % (answer_path, exc))
        return 2

    constraints, rows = run(task, answer)

    print("Constraint check for %s against %s" % (answer_path, task_path))
    if not rows and not constraints:
        print("No recognized text constraints were found in %s." % task_path)
    for status, name, detail in rows:
        print("[%s] %s: %s" % (status, name, detail))

    unparsed = unparsed_sentences(task)
    if unparsed:
        print("UNPARSED constraint-like sentence(s) -- check these by hand:")
        for sent in unparsed:
            print("  - " + sent)

    passed = sum(1 for r in rows if r[0] == "PASS")
    failed = sum(1 for r in rows if r[0] == "FAIL")
    manual = sum(1 for r in rows if r[0] == "MANUAL")
    print("SUMMARY: %d passed, %d failed, %d manual, %d unparsed constraint sentence(s)"
          % (passed, failed, manual, len(unparsed)))

    if failed:
        print("ACTION: fix every FAIL, then rerun this script before replying.")
        return 1
    if unparsed:
        print("ACTION: check the UNPARSED sentence(s) by hand before replying; "
              "do not assume they passed.")
        return 2
    if not rows:
        print("ACTION: no recognized constraint was checked; verify TASK.md by hand.")
        return 2
    print("ACTION: all recognized constraints passed. Re-read the answer file, then reply.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
