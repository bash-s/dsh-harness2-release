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
    words with all capital letters should appear less/more than N times
    refrain from the use of any commas / no commas
    Include keywords ['a', 'b'] / Do not include keywords ['a', 'b']
    title wrapped in double angular brackets
    the word X / the letter X should appear at least N times
    There should be N paragraphs. Paragraph K must start with word W
    Your response must have N sections. Mark ... with Section X
    exactly / at least N bullet points
    At the end of your response ... add a postscript starting with P.S.
    Finish your response with this exact phrase <P>. No other words should follow
    Start your response with ...

Key semantics:
  * Paragraph blocks are the non-empty pieces of response.split("\\n\\n").
    The first word of paragraph K is the first whitespace-delimited token of
    that block, so a "Section 1" line at the top of block 1 counts as
    paragraph 1's first token.
  * All-capital words are tokens whose cased letters are all uppercase
    (e.g. "P.S.", "OK", "I"); title-case words like "Section" are not.
  * The postscript marker is matched case-insensitively on the last non-empty
    line, so a required "P.S." may be written "p.s." when an all-capital-word
    limit forbids uppercase tokens.
  * Excluded keywords are checked both as whole words and as case-insensitive
    substrings.
"""

import argparse
import re
import sys
from pathlib import Path


TOKEN_RE = re.compile(r"[A-Za-z]+(?:[.'\u2019\-][A-Za-z]+)*\.?")
BULLET_STAR_RE = re.compile(r"^\s*\*[^\*].*$", re.M)
BULLET_DASH_RE = re.compile(r"^\s*-.*$", re.M)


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
        r"the letter ['\"]?([A-Za-z])['\"]? should appear at least (\d+) times?",
        task_text,
        re.I,
    )
    if m:
        rules["letter_min"] = (m.group(1), int(m.group(2)))

    m = re.search(
        r"words with all capital letters should appear"
        r"\s+(less than|more than|at least|greater than)\s+(\d+)\s+times?",
        task_text,
        re.I,
    )
    if m:
        rel = m.group(1).lower()
        rel = "lt" if rel == "less than" else "gt" if rel in ("more than", "greater than") else "ge"
        rules["capital_word_limit"] = (rel, int(m.group(2)))

    m = re.search(r"There should be (?:exactly )?(\d+) paragraphs?\b", task_text, re.I)
    if not m:
        m = re.search(r"(?:must|should) (?:have|contain) (\d+) paragraphs?\b", task_text, re.I)
    if m:
        rules["num_paragraphs"] = int(m.group(1))

    m = re.search(
        r"Paragraph (\d+) must start with (?:the )?word ['\"]?([A-Za-z0-9_-]+)",
        task_text,
        re.I,
    )
    if m:
        rules["nth_paragraph_first_word"] = (int(m.group(1)), m.group(2))

    m = re.search(r"(?:must|should) (?:have|contain) (\d+) sections?\b", task_text, re.I)
    if not m:
        m = re.search(r"must have (\d+) sections?\b", task_text, re.I)
    if m:
        rules["num_sections"] = int(m.group(1))

    m = re.search(
        r"(exactly|at least|contain|have)\s+(\d+)\s+bullet points?\b",
        task_text,
        re.I,
    )
    if not m:
        m = re.search(r"(exactly|at least)\s+(\d+)\s+bullet points?\b", task_text, re.I)
    if m:
        word = m.group(1).lower()
        rel = "exact" if word in ("exactly", "contain", "have") else "at least"
        rules["bullet_points"] = (rel, int(m.group(2)))

    m = re.search(
        r"postscript starting with\s+([A-Za-z][A-Za-z.]*)",
        task_text,
        re.I,
    )
    if m:
        rules["postscript_marker"] = m.group(1)

    m = re.search(
        r"(?:^|[.!?]\s+)Start your response with ['\"](.+?)['\"]",
        task_text,
        re.I,
    )
    if m:
        rules["start_phrase"] = m.group(1)
    else:
        m = re.search(
            r"(?:^|[.!?]\s+)(?:start|begin) (?:your response )?with (?:the )?word ['\"]?([A-Za-z0-9_-]+)['\"]?",
            task_text,
            re.I,
        )
        if m:
            rules["start_word"] = m.group(1)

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
        cap = rules.get("capital_word_limit")
        if cap and cap[0] == "lt" and cap[1] <= 1:
            phrase = " ".join(
                tok.lower() if is_all_caps_token(tok) else tok
                for tok in phrase.split(" ")
            )
        rules["end_phrase_raw"] = raw
        rules["end_phrase"] = phrase

    return rules


def word_count(text):
    return len(text.split())


def keyword_hits(text, keyword):
    return len(re.findall(r"(?i)\b" + re.escape(keyword) + r"\b", text))


def substring_hits(text, keyword):
    return text.lower().count(keyword.lower())


def is_all_caps_token(token):
    return any(ch.isalpha() for ch in token) and token.isupper()


def all_caps_tokens(text):
    return [tok for tok in TOKEN_RE.findall(text) if is_all_caps_token(tok)]


def paragraph_blocks(text):
    text = text.replace("\r\n", "\n")
    return [block for block in text.split("\n\n") if block.strip()]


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
        term_count = len(re.findall(r"[.!?]", answer))
        segments = len([s for s in re.split(r"[.!?]+", answer) if s.strip()])
        record(
            segments >= rules["min_sentences"],
            "sentence_count",
            f"{segments} non-empty sentence segments and {term_count} terminator character(s) (need >= {rules['min_sentences']} sentences)",
        )

    if "min_placeholders" in rules:
        slots = re.findall(r"\[[^\[\]\n]+\]", answer)
        record(
            len(slots) >= rules["min_placeholders"],
            "placeholders",
            f"{len(slots)} bracket placeholder occurrence(s), {len(set(slots))} distinct (need >= {rules['min_placeholders']})",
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

    if "letter_min" in rules:
        letter, minimum = rules["letter_min"]
        n = answer.lower().count(letter.lower())
        record(
            n >= minimum,
            f"letter_min[{letter}]",
            f"{n} occurrence(s) of letter {letter!r} (need >= {minimum})",
        )

    if "capital_word_limit" in rules:
        rel, limit = rules["capital_word_limit"]
        tokens = all_caps_tokens(answer)
        n = len(tokens)
        if rel == "lt":
            ok = n < limit
            need = f"need < {limit}"
        elif rel == "gt":
            ok = n > limit
            need = f"need > {limit}"
        else:
            ok = n >= limit
            need = f"need >= {limit}"
        record(
            ok,
            "capital_word_limit",
            f"{n} all-capital word(s) {tokens!r} ({need}); title-case words like 'Section' do not count",
        )

    if "num_paragraphs" in rules or "nth_paragraph_first_word" in rules:
        blocks = paragraph_blocks(answer)
        firsts = [(b.strip().split()[0] if b.strip().split() else "") for b in blocks]
        if "num_paragraphs" in rules:
            record(
                len(blocks) == rules["num_paragraphs"],
                "paragraph_count",
                f"{len(blocks)} non-empty '\\n\\n' block(s) (need exactly {rules['num_paragraphs']}); first tokens {firsts!r}",
            )
        if "nth_paragraph_first_word" in rules:
            nth, word = rules["nth_paragraph_first_word"]
            if 1 <= nth <= len(blocks):
                first = blocks[nth - 1].strip().split()
                first_token = first[0].lstrip("'\"") if first else ""
                ok = first_token.lower() == word.lower()
                detail = f"paragraph {nth} starts {first_token!r} (need {word!r}); first tokens {firsts!r}"
            else:
                ok = False
                detail = f"paragraph {nth} missing; only {len(blocks)} block(s) with first tokens {firsts!r}"
            record(ok, "nth_paragraph_first_word", detail)

    if "num_sections" in rules:
        markers = re.findall(r"\bSection\s*(\d+)\b", answer)
        nums = [int(x) for x in markers]
        want = rules["num_sections"]
        ok = len(nums) >= want and nums[:want] == list(range(1, want + 1))
        record(
            ok,
            "sections",
            f"markers {['Section ' + str(x) for x in nums]!r} (need Section 1..{want} in order)",
        )

    if "bullet_points" in rules:
        rel, want = rules["bullet_points"]
        star = BULLET_STAR_RE.findall(answer)
        dash = BULLET_DASH_RE.findall(answer)
        n = len(star) + len(dash)
        if rel == "exact":
            ok = n == want
            need = f"need exactly {want}"
        else:
            ok = n >= want
            need = f"need at least {want}"
        record(
            ok,
            "bullet_points",
            f"{n} markdown bullet line(s) ({len(star)} '*', {len(dash)} '-') ({need})",
        )

    if "postscript_marker" in rules:
        marker = rules["postscript_marker"]
        nonempty = [line for line in answer.splitlines() if line.strip()]
        last = nonempty[-1].strip() if nonempty else ""
        low = last.lower()
        m_low = marker.lower()
        ok = low.startswith(m_low) or low.startswith(m_low.rstrip("."))
        record(
            ok,
            "postscript",
            f"last line {last[:90]!r} (need it to start with {marker!r}, case-insensitive)",
        )

    if "start_phrase" in rules:
        target = rules["start_phrase"]
        ok = answer.lstrip().lower().startswith(target.lower())
        record(ok, "start_phrase", f"starts {answer.strip()[:60]!r} (need {target!r})")

    if "start_word" in rules:
        word = rules["start_word"]
        first = answer.strip().split()
        first_token = first[0].lstrip("'\"") if first else ""
        ok = first_token.lower() == word.lower()
        record(ok, "start_word", f"first token {first_token!r} (need {word!r})")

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
            task_path = next(
                (p for p in (answer_path.parent / "TASK.md", answer_path.parent / "task.md") if p.is_file()),
                None,
            )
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
