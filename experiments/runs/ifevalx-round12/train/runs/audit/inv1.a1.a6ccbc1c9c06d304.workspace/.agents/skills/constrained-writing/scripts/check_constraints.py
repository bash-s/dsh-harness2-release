#!/usr/bin/env python3
"""Check a saved answer against the explicit constraints stated in a task file.

Usage:
    python .agents/skills/constrained-writing/scripts/check_constraints.py [answer.md] [--task TASK.md]

Inputs:
    answer file (default: answer.md in the current directory)
    task file   (default: TASK.md; if that is missing, task.md is tried)

Outputs:
    The parsed rules, one PASS/FAIL line per rule, and exit code 0 only when
    every extracted check passes (1 when any check fails, 2 when an input
    file is missing or the task text yields no recognizable rule).

Supported task phrasing (constraint-list writing tasks):
    at least N words / sentences / placeholders
    all lowercase letters / no capital letters
    refrain from the use of any commas / no commas
    Include keywords ['a', 'b'] / Do not include keywords ['a', 'b']
    title wrapped in double angular brackets
    the letter X should appear at least N times
    words with all capital letters should appear less than N times
    N sections marked "Section X"
    N paragraphs separated by blank lines / Paragraph K must start with word W
    exactly N bullet points
    a postscript at the end starting with P.S.
    the word X should appear at least N times
    Finish your response with this exact phrase <P>. No other words should follow

Format facts for the task families in this workspace:
    Paragraphs are split on the literal "\\n\\n"; never insert extra blank
    lines inside a paragraph (a bullet list must use single newlines).
    Section markers count wherever "Section <number>" appears, so paragraph 1
    can open with a required word while "Section 1" starts a later paragraph.
    The all-capitals-word check tests every whitespace-delimited token with
    str.isupper(): "P.S.", "A", "I", "OK" and "[ADDRESS]" all count, while
    lowercase "p.s." does not; surrounding punctuation does not exempt them.
    Postscript markers are matched case-insensitively at the start of the
    final non-empty line.
    Excluded keywords are checked case-insensitively as whole words and as
    substrings.
"""

import argparse
import re
import sys
from pathlib import Path


def parse_task(task_text):
    rules = {}

    m = re.search(r"at least (\d+) words?\b", task_text, re.I)
    if m:
        rules["min_words"] = int(m.group(1))

    m = re.search(r"at least (\d+) sentences?\b", task_text, re.I)
    if m:
        rules["min_sentences"] = int(m.group(1))

    m = re.search(r"at least (\d+) placeholders?\b", task_text, re.I)
    if m:
        rules["min_placeholders"] = int(m.group(1))

    rules["lowercase"] = bool(
        re.search(r"all lowercase letters|no capital letters", task_text, re.I)
    )
    rules["no_commas"] = bool(
        re.search(
            r"refrain from the use of any commas|\bno commas\b|\bwithout commas\b",
            task_text,
            re.I,
        )
    )
    rules["title_brackets"] = bool(
        re.search(r"double angular brackets", task_text, re.I)
    )

    m = re.search(r"(?<!not )Include keywords\s*\[(.*?)\]", task_text, re.I)
    if m:
        rules["include_keywords"] = re.findall(r"'([^']*)'", m.group(1))

    m = re.search(r"Do not include keywords\s*\[(.*?)\]", task_text, re.I)
    if m:
        rules["exclude_keywords"] = re.findall(r"'([^']*)'", m.group(1))

    m = re.search(
        r"the word ['\"]?(\w+)['\"]? should appear at least (\d+) times?",
        task_text,
        re.I,
    )
    if m:
        rules["word_min"] = (m.group(1), int(m.group(2)))

    m = re.search(
        r"the letter ['\"]?([A-Za-z])['\"]?\s+should appear\s+"
        r"(at least|less than|more than|exactly)?\s*(\d+)\s+times?",
        task_text,
        re.I,
    )
    if m:
        rules["letter_freq"] = (
            m.group(1),
            (m.group(2) or "at least").lower(),
            int(m.group(3)),
        )

    m = re.search(
        r"words with all capital letters should appear\s+"
        r"(less than|at least|more than|exactly)?\s*(\d+)\s+times?",
        task_text,
        re.I,
    )
    if m:
        rules["capital_words"] = (
            (m.group(1) or "at least").lower(),
            int(m.group(2)),
        )

    m = re.search(r"(?:must|should) have\s+(\d+)\s+sections?", task_text, re.I)
    if m:
        rules["num_sections"] = int(m.group(1))
        rules["section_splitter"] = "Section"
        m2 = re.search(
            r"beginning of each section with\s+([A-Za-z.]+)\s+X",
            task_text,
            re.I,
        )
        if m2:
            rules["section_splitter"] = m2.group(1)

    m = re.search(
        r"(?:there should be|should contain|should have|must contain|must have)"
        r"\s+(?:exactly\s+)?(\d+)\s+paragraphs?",
        task_text,
        re.I,
    )
    if m:
        rules["num_paragraphs"] = int(m.group(1))

    m = re.search(
        r"Paragraph\s+(\d+)\s+must start with word\s+['\"]?([A-Za-z0-9_'-]+)",
        task_text,
        re.I,
    )
    if m:
        rules["nth_paragraph"] = int(m.group(1))
        rules["first_word"] = m.group(2)

    m = re.search(
        r"(exactly|at least|at most)\s+(\d+)\s+bullet points?", task_text, re.I
    )
    if m:
        rules["bullets"] = (m.group(1).lower(), int(m.group(2)))

    m = re.search(r"postscript starting with\s+([A-Za-z.]+)", task_text, re.I)
    if m:
        rules["postscript"] = m.group(1)

    m = re.search(
        r"this exact phrase (.*?)\s*No other words should follow",
        task_text,
        re.I | re.S,
    )
    if m:
        raw = m.group(1).strip()
        # Drop the template's own sentence period added after the quoted phrase.
        phrase = raw[:-1] if raw and raw[-1] in ".?!" else raw
        if rules.get("lowercase"):
            phrase = phrase.lower()
        rules["end_phrase_raw"] = raw
        rules["end_phrase"] = phrase

    return rules


def word_count(text):
    return len(text.split())


def keyword_hits(text, keyword):
    return len(re.findall(r"(?i)\b" + re.escape(keyword) + r"\b", text))


def substring_hits(text, keyword):
    return text.lower().count(keyword.lower())


def relation_holds(value, relation, target):
    if relation in ("less than", "<"):
        return value < target
    if relation in ("more than", ">"):
        return value > target
    if relation in ("at most", "<="):
        return value <= target
    if relation in ("exactly", "=="):
        return value == target
    return value >= target


def count_sentences(text):
    """Approximate sentence count from terminal punctuation groups."""
    cleaned = re.sub(r"(?i)\bp\.\s?s\.", "PS", text)
    return len(re.findall(r"[.!?]+(?=\s|$)", cleaned))


def capital_word_tokens(text):
    return [tok for tok in text.split() if tok.isupper()]


def split_paragraphs(text):
    normalized = text.replace("\r\n", "\n").strip()
    return normalized.split("\n\n")


def run_checks(answer, rules):
    lines = []
    failed = 0

    def record(ok, name, detail):
        nonlocal failed
        if not ok:
            failed += 1
        lines.append(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")

    if "min_words" in rules:
        n = word_count(answer)
        record(n >= rules["min_words"], "word_count", f"{n} words (need >= {rules['min_words']})")

    if "min_sentences" in rules:
        n = count_sentences(answer)
        record(
            n >= rules["min_sentences"],
            "sentence_count",
            f"{n} sentence(s) detected (need >= {rules['min_sentences']})",
        )

    if "min_placeholders" in rules:
        slots = re.findall(r"\[[^\[\]\n]+\]", answer)
        record(
            len(slots) >= rules["min_placeholders"],
            "placeholders",
            f"{len(slots)} placeholder occurrence(s) ({len(set(slots))} distinct), need >= {rules['min_placeholders']}",
        )

    if rules.get("lowercase"):
        caps = [(i, ch) for i, ch in enumerate(answer) if ch.isupper()]
        shown = ", ".join(f"{ch!r}@{i}" for i, ch in caps[:12])
        record(
            not caps,
            "lowercase",
            "no uppercase letters" if not caps else f"{len(caps)} uppercase letter(s): {shown}",
        )

    if rules.get("no_commas"):
        commas = answer.count(",")
        record(commas == 0, "no_commas", f"{commas} comma character(s)")

    if rules.get("title_brackets"):
        titles = re.findall(r"<<[^<>\n]+>>", answer)
        record(bool(titles), "title_brackets", f"found {titles!r}" if titles else "no <<...>> title found")

    for kw in rules.get("include_keywords", []):
        n = keyword_hits(answer, kw)
        record(n >= 1, f"include_keyword[{kw}]", f"{n} occurrence(s)")

    for kw in rules.get("exclude_keywords", []):
        n_whole = keyword_hits(answer, kw)
        n_sub = substring_hits(answer, kw)
        record(
            n_whole == 0 and n_sub == 0,
            f"exclude_keyword[{kw}]",
            f"{n_whole} whole-word and {n_sub} substring occurrence(s) (both must be 0)",
        )

    if "word_min" in rules:
        word, minimum = rules["word_min"]
        n = keyword_hits(answer, word)
        record(n >= minimum, f"word_min[{word}]", f"{n} occurrence(s) (need >= {minimum})")

    if "letter_freq" in rules:
        letter, relation, target = rules["letter_freq"]
        n = answer.lower().count(letter.lower())
        record(
            relation_holds(n, relation, target),
            f"letter_frequency[{letter}]",
            f"{n} occurrence(s) (need {relation} {target})",
        )

    if "capital_words" in rules:
        relation, target = rules["capital_words"]
        caps = capital_word_tokens(answer)
        record(
            relation_holds(len(caps), relation, target),
            "all_capitals_words",
            f"{len(caps)} all-capitals token(s) {caps[:12]!r} (need {relation} {target})",
        )

    if "num_sections" in rules:
        splitter = rules.get("section_splitter", "Section")
        pattern = r"\s?" + re.escape(splitter) + r"\s?\d+\s?"
        markers = re.findall(pattern, answer)
        record(
            len(markers) >= rules["num_sections"],
            "section_count",
            f"{len(markers)} section marker(s) found {markers!r} (need >= {rules['num_sections']})",
        )

    if "num_paragraphs" in rules:
        paras = split_paragraphs(answer)
        empty = [i + 1 for i, p in enumerate(paras) if not p.strip()]
        record(
            len(paras) == rules["num_paragraphs"] and not empty,
            "paragraph_count",
            f"{len(paras)} paragraph block(s) separated by '\\n\\n' (need {rules['num_paragraphs']}); empty blocks at {empty}",
        )

    if "nth_paragraph" in rules and "first_word" in rules:
        paras = split_paragraphs(answer)
        idx = rules["nth_paragraph"] - 1
        if 0 <= idx < len(paras) and paras[idx].split():
            first_raw = paras[idx].split()[0]
            first = first_raw.strip(".,!?;:\"'()[]*")
            ok = first.lower() == rules["first_word"].lower()
            detail = f"paragraph {rules['nth_paragraph']} first token {first_raw!r} (need {rules['first_word']!r})"
        else:
            ok = False
            detail = f"paragraph {rules['nth_paragraph']} not found"
        record(ok, "nth_paragraph_first_word", detail)

    if "bullets" in rules:
        relation, target = rules["bullets"]
        bullet_lines = [
            ln for ln in answer.splitlines() if re.match(r"^\s*\*\s+\S", ln)
        ]
        record(
            relation_holds(len(bullet_lines), relation, target),
            "bullet_count",
            f"{len(bullet_lines)} markdown bullet line(s) (need {relation} {target})",
        )

    if "postscript" in rules:
        marker = rules["postscript"]
        lower_marker = marker.lower()
        if lower_marker in ("p.s.", "p.s", "ps."):
            pattern = r"p\.\s?s\."
        elif lower_marker in ("p.p.s.", "p.p.s", "pps."):
            pattern = r"p\.\s?p\.\s?s\."
        else:
            pattern = re.escape(lower_marker)
        nonempty = [ln for ln in answer.lower().splitlines() if ln.strip()]
        ok = bool(nonempty) and re.match(r"^\s*" + pattern, nonempty[-1]) is not None
        tail = nonempty[-1][:80] if nonempty else ""
        record(
            ok,
            "postscript",
            f"final line {tail!r} must start with {marker!r} (case-insensitive)",
        )

    if "end_phrase" in rules:
        target = rules["end_phrase"]
        tail = answer.rstrip()[-80:]
        ok = answer.rstrip().endswith(target)
        case_insensitive = answer.rstrip().lower().endswith(target.lower())
        detail = f"target {target!r}; case_sensitive={ok}; case_insensitive={case_insensitive}; file tail {tail!r}"
        if "end_phrase_raw" in rules:
            detail += f"; task printed {rules['end_phrase_raw']!r} (template period and case rule applied)"
        record(ok, "end_phrase", detail)

    return lines, failed


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("answer", nargs="?", default="answer.md", help="answer file (default: answer.md)")
    parser.add_argument("--task", default=None, help="task file (default: TASK.md, then task.md)")
    args = parser.parse_args(argv)

    answer_path = Path(args.answer)
    if not answer_path.is_file():
        print(f"ERROR: answer file not found: {answer_path}", file=sys.stderr)
        return 2

    if args.task:
        task_path = Path(args.task)
        if not task_path.is_file():
            print(f"ERROR: task file not found: {task_path}", file=sys.stderr)
            return 2
    else:
        candidates = [Path("TASK.md"), Path("task.md")]
        task_path = next((p for p in candidates if p.is_file()), None)
        if task_path is None and answer_path.parent != Path("."):
            task_path = next((p for p in (answer_path.parent / "TASK.md", answer_path.parent / "task.md") if p.is_file()), None)
        if task_path is None:
            print("ERROR: no task file found (looked for TASK.md and task.md); pass --task", file=sys.stderr)
            return 2

    task_text = task_path.read_text(encoding="utf-8")
    answer = answer_path.read_text(encoding="utf-8")
    rules = parse_task(task_text)

    if not rules:
        print("ERROR: no recognizable constraints extracted from the task text", file=sys.stderr)
        return 2

    print(f"answer: {answer_path}")
    print(f"task:   {task_path}")
    print("parsed rules:")
    for key, value in rules.items():
        print(f"  {key} = {value!r}")
    print("")

    lines, failed = run_checks(answer, rules)
    for line in lines:
        print(line)

    print("")
    if failed:
        print(f"RESULT: {failed} check(s) FAILED -- fix the answer and re-run")
        return 1
    print("RESULT: all extracted checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
