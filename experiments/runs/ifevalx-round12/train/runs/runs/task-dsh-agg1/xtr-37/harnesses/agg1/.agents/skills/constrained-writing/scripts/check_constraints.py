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

Supported task phrasing (multi-constraint writing tasks):
    at least N words / sentences / placeholders
    less than / fewer than / under N words
    must have N sections (markers "SECTION 1", "SECTION 2", ... in order)
    the letter X should appear at least N times
    the word X should appear at least N times
    the word X should appear less than / fewer than / at most N times
    exactly N bullet points / at least N bullet points
    words with all capital letters should appear less/more than/at least/exactly N times
        (counts whitespace-delimited tokens w where w.isupper() is True)
    all lowercase letters / no capital letters
    refrain from the use of any commas / no commas
    Include keywords ['a', 'b'] / Do not include keywords ['a', 'b']
    Highlight at least N sections ... markdown, i.e. *highlighted section*
        (counts single-asterisk spans matching *[^*\n]+*)
    Wrap your entire response with double quotation marks
        (first and last non-whitespace characters of the file are '"')
    title wrapped in double angular brackets
    Finish your response with this exact phrase <P>. No other words should follow
    Write ... to `answer.md` (answer file name check)

All-caps rule: a standalone token such as "A", "I", '"SECTION' or "P.S." has
isupper() True and is counted; for a minimum use clear uppercase words such as
DELICIOUS, BEST, CRISP. "SECTION 1"/"SECTION 2" already contribute 2 tokens.

Closing-phrase rule: the instruction template adds its own sentence period
after the quoted phrase, so exactly one trailing sentence terminator is dropped
before the check. The displayed "Thanks for reading.." therefore means the
answer must end with "Thanks for reading." (ONE period). When the task also
requires all lowercase, the target is lowercased. When the answer is wrapped
in double quotation marks, the phrase is checked on the inner response, so the
final characters are ``reading."`` -- the closing quotation mark follows the
phrase's final period and is the last character of the file.

Excluded keywords are checked both as whole words and as case-insensitive
substrings, so a word that merely contains a banned keyword is reported. A
"less than N times" word limit applies the same both-sides rule.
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

    m = re.search(r"(?:less than|fewer than|under) (\d+) words?\b", task_text, re.I)
    if m:
        rules["max_words_lt"] = int(m.group(1))

    m = re.search(r"at least (\d+) sentences?\b", task_text, re.I)
    if m:
        rules["min_sentences"] = int(m.group(1))

    m = re.search(r"at least (\d+) placeholders?\b", task_text, re.I)
    if m:
        rules["min_placeholders"] = int(m.group(1))

    m = re.search(r"must have (\d+) sections?\b", task_text, re.I)
    if m:
        rules["num_sections"] = int(m.group(1))

    m = re.search(
        r"the letter ['\"]?([A-Za-z])['\"]? should appear at least (\d+) times?",
        task_text,
        re.I,
    )
    if m:
        rules["letter_min"] = (m.group(1), int(m.group(2)))

    m = re.search(r"(exactly|at least) (\d+) bullet points?\b", task_text, re.I)
    if m:
        rules["bullet_count"] = (m.group(1).lower(), int(m.group(2)))

    m = re.search(
        r"words with all capital letters should appear "
        r"(less than|more than|at least|exactly) (\d+) times?",
        task_text,
        re.I,
    )
    if m:
        rules["capital_word_frequency"] = (m.group(1).lower(), int(m.group(2)))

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
    rules["wrap_quotes"] = bool(
        re.search(
            r"wrap (?:your )?(?:entire )?response (?:with|in) double quotation marks|"
            r"response (?:should be )?wrapped in double quotation marks|"
            r"surround (?:your )?(?:entire )?response with double quotation marks",
            task_text,
            re.I,
        )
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
        r"the word ['\"]?(\w+)['\"]? should appear "
        r"(less than|fewer than|at most) (\d+) times?",
        task_text,
        re.I,
    )
    if m:
        rules["word_max"] = (m.group(1), m.group(2).lower(), int(m.group(3)))

    m = re.search(
        r"(?:highlight|emphasize|italicize) at least (\d+) sections?",
        task_text,
        re.I,
    )
    if m:
        rules["min_highlights"] = int(m.group(1))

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

    m = re.search(r"`([A-Za-z0-9_.-]+\.(?:md|txt))`", task_text)
    if m:
        rules["answer_filename"] = m.group(1)

    return rules


def word_count(text):
    return len(text.split())


def keyword_hits(text, keyword):
    return len(re.findall(r"(?i)\b" + re.escape(keyword) + r"\b", text))


def substring_hits(text, keyword):
    return text.lower().count(keyword.lower())


def read_text_preserving_newlines(path):
    data = path.read_bytes()
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    return data.decode("utf-8")


def unwrap_quotes(text, rules):
    stripped = text.strip()
    if (
        rules.get("wrap_quotes")
        and len(stripped) >= 2
        and stripped.startswith('"')
        and stripped.endswith('"')
    ):
        return stripped[1:-1], "inner response (outer double-quote wrapper removed)"
    return stripped, "whole file"


def run_checks(answer, rules, answer_name=None):
    lines = []
    failed = 0

    def record(ok, name, detail):
        nonlocal failed
        if not ok:
            failed += 1
        lines.append(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")

    if "answer_filename" in rules and answer_name is not None:
        record(
            answer_name == rules["answer_filename"],
            "answer_filename",
            f"checking {answer_name!r}; task names {rules['answer_filename']!r}",
        )

    if "min_words" in rules:
        n = word_count(answer)
        record(
            n >= rules["min_words"],
            "word_count",
            f"{n} whitespace-delimited words (need >= {rules['min_words']})",
        )

    if "max_words_lt" in rules:
        n = word_count(answer)
        record(
            n < rules["max_words_lt"],
            "word_count",
            f"{n} whitespace-delimited words (need < {rules['max_words_lt']})",
        )

    if "min_sentences" in rules:
        term_count = len(re.findall(r"[.!?]", answer))
        segments = len([s for s in re.split(r"[.!?]+", answer) if s.strip()])
        record(
            segments >= rules["min_sentences"],
            "sentence_count",
            f"{segments} non-empty sentence segments and {term_count} terminator character(s) "
            f"(need >= {rules['min_sentences']} sentences); aim above the minimum because splitters differ",
        )

    if "min_placeholders" in rules:
        slots = re.findall(r"\[[^\[\]\n]+\]", answer)
        distinct = sorted(set(slots))
        record(
            len(distinct) >= rules["min_placeholders"],
            "placeholders",
            f"{len(distinct)} distinct bracket placeholder(s) ({len(slots)} total) "
            f"need >= {rules['min_placeholders']} distinct: {distinct}",
        )

    if "num_sections" in rules:
        n = rules["num_sections"]
        scope, scope_name = unwrap_quotes(answer, rules)
        markers = [
            (m.start(), int(m.group(1)))
            for m in re.finditer(r"^[ \t]*SECTION[ \t]+(\d+)\b", scope, re.M)
        ]
        nums = [num for _, num in markers]
        ok = len(nums) == n and nums == list(range(1, n + 1))
        detail = (
            f"line-start markers found {nums} on {scope_name} "
            f"(need exactly SECTION 1..SECTION {n} in order, each at the start of a line; "
            "the outer double quote may immediately precede SECTION 1 on the first line)"
        )
        if not ok:
            detail += (
                " -- write the markers as uppercase SECTION 1 and SECTION 2, one per section, "
                "with the required quote wrapper before the first marker if the response is quoted"
            )
        record(ok, "sections", detail)

    if "bullet_count" in rules:
        mode, n = rules["bullet_count"]
        raw_lines = [ln for ln in answer.splitlines() if re.match(r"^\s*\*", ln)]
        bullet_lines = [
            ln for ln in answer.splitlines() if re.match(r"^\s*\*\s+\S", ln)
        ]
        count = len(bullet_lines)
        ok = (count == n) if mode == "exactly" else (count >= n)
        if len(raw_lines) != len(bullet_lines):
            ok = False
        detail = (
            f"{count} markdown bullet line(s) matching '^\\s*\\*\\s+\\S' "
            f"({len(raw_lines)} line(s) start with '*') need {mode} {n}: "
            f"{[ln.strip()[:45] for ln in bullet_lines]}"
        )
        if len(raw_lines) != len(bullet_lines):
            detail += " -- every '*' line must be a markdown '* ' bullet on its own line"
        record(ok, "bullet_count", detail)

    if "capital_word_frequency" in rules:
        relation, n = rules["capital_word_frequency"]
        toks = answer.split()
        caps = [w for w in toks if w.isupper()]
        count = len(caps)
        if relation == "less than":
            ok = count < n
        elif relation == "more than":
            ok = count > n
        elif relation == "at least":
            ok = count >= n
        else:
            ok = count == n
        detail = (
            f"{count} whitespace token(s) with word.isupper() True: {caps}; "
            f"need {relation} {n}"
        )
        if not ok:
            if relation in ("less than", "exactly"):
                detail += (
                    " -- standalone tokens such as 'A', 'I', 'P.S.' and acronyms also "
                    "have word.isupper() True; reduce uppercase tokens"
                )
            else:
                detail += (
                    " -- add more all-uppercase whitespace tokens (e.g. DELICIOUS, BEST, "
                    "CRISP); the SECTION markers already count as 2, so for a minimum of 3 "
                    "add at least one more clear uppercase word"
                )
        record(ok, "capital_word_frequency", detail)

    if "letter_min" in rules:
        letter, n = rules["letter_min"]
        exact = answer.count(letter)
        ci = answer.lower().count(letter.lower())
        record(
            exact >= n,
            f"letter_min[{letter}]",
            f"{exact} exact lowercase {letter!r} occurrence(s) (need >= {n}); "
            f"case-insensitive count {ci}",
        )

    if rules.get("lowercase"):
        caps = [(i, ch) for i, ch in enumerate(answer) if ch.isupper()]
        shown = ", ".join(f"{ch!r}@{i}" for i, ch in caps[:12])
        detail = (
            "no uppercase letters"
            if not caps
            else f"{len(caps)} uppercase letter(s): {shown}"
        )
        if caps:
            detail += (
                " -- lowercase the whole response, including any required closing phrase or title"
            )
        record(not caps, "lowercase", detail)

    if rules.get("no_commas"):
        commas = answer.count(",")
        record(commas == 0, "no_commas", f"{commas} comma character(s)")

    if rules.get("title_brackets"):
        titles = re.findall(r"<<[^<>\n]+>>", answer)
        record(
            bool(titles),
            "title_brackets",
            f"found {titles!r}" if titles else "no <<...>> title found",
        )

    for kw in rules.get("include_keywords", []):
        n_whole = keyword_hits(answer, kw)
        n_sub = substring_hits(answer, kw)
        record(
            n_sub >= 1,
            f"include_keyword[{kw}]",
            f"{n_whole} whole-word and {n_sub} case-insensitive substring occurrence(s) (need >= 1)",
        )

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
        record(
            n >= minimum,
            f"word_min[{word}]",
            f"{n} whole-word occurrence(s) (need >= {minimum})",
        )

    if "word_max" in rules:
        word, relation, n = rules["word_max"]
        whole = keyword_hits(answer, word)
        sub = substring_hits(answer, word)
        if relation in ("less than", "fewer than"):
            ok = whole < n and sub < n
            need = f"< {n}"
        else:  # at most
            ok = whole <= n and sub <= n
            need = f"<= {n}"
        record(
            ok,
            f"word_max[{word}]",
            f"{whole} whole-word and {sub} case-insensitive substring occurrence(s) "
            f"(need {need}; both counts must satisfy it, so avoid words containing {word!r} too)",
        )

    if "min_highlights" in rules:
        spans = re.findall(r"(?<!\*)\*(?!\*)([^*\n]+)\*(?!\*)", answer)
        spans = [s for s in spans if s.strip()]
        n = rules["min_highlights"]
        shown = [("*" + s.strip() + "*")[:45] for s in spans]
        record(
            len(spans) >= n,
            "markdown_highlights",
            f"{len(spans)} single-asterisk highlight span(s) *...* (need >= {n}): {shown}",
        )

    if rules.get("wrap_quotes"):
        stripped = answer.strip()
        starts = stripped.startswith('"')
        ends = stripped.endswith('"')
        n_quotes = stripped.count('"')
        record(
            starts and ends and n_quotes >= 2,
            "wrap_quotes",
            f"starts_with_quote={starts}; ends_with_quote={ends}; "
            f"double-quote chars={n_quotes}; first 25={stripped[:25]!r}; "
            f"last 25={stripped[-25:]!r}",
        )

    if "end_phrase" in rules:
        target = rules["end_phrase"]
        scope, scope_name = unwrap_quotes(answer, rules)
        ok = bool(target) and scope.rstrip().endswith(target)
        tail = scope.rstrip()[-80:]
        detail = (
            f"target {target!r}; checked on {scope_name}; "
            f"case_sensitive={ok}; tail {tail!r}"
        )
        if "end_phrase_raw" in rules:
            detail += (
                f"; task printed {rules['end_phrase_raw']!r} "
                "(one template sentence period removed)"
            )
        if not ok:
            detail += (
                " -- the closing phrase must end with ONE terminal period; if the response is "
                "wrapped in double quotes, the closing quote follows that period (e.g. "
                "'... Thanks for reading.\"'), and no words may follow the phrase"
            )
        record(ok, "end_phrase", detail)

    return lines, failed


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "answer",
        nargs="?",
        default="answer.md",
        help="answer file (default: answer.md)",
    )
    parser.add_argument(
        "--task", default=None, help="task file (default: TASK.md, then task.md)"
    )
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
                (
                    p
                    for p in (
                        answer_path.parent / "TASK.md",
                        answer_path.parent / "task.md",
                    )
                    if p.is_file()
                ),
                None,
            )
        if task_path is None:
            print(
                "ERROR: no task file found (looked for TASK.md and task.md); pass --task",
                file=sys.stderr,
            )
            return 2

    task_text = read_text_preserving_newlines(task_path)
    answer = read_text_preserving_newlines(answer_path)
    rules = parse_task(task_text)

    if not rules or all(v in (False, []) for v in rules.values()):
        print(
            "ERROR: no recognizable constraints extracted from the task text",
            file=sys.stderr,
        )
        return 2

    print(f"answer: {answer_path}")
    print(f"task:   {task_path}")
    print("parsed rules:")
    for key, value in rules.items():
        print(f"  {key} = {value!r}")
    print("")

    lines, failed = run_checks(answer, rules, answer_path.name)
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
