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
    must have N sections (markers "Section 1", "Section 2", ... in order)
    the letter X should appear at least N times
    the word X should appear at least N times
    the word X should appear less than / fewer than / at most N times
    There should be N paragraphs ... Paragraph K must start with word W
        (paragraphs are split on the LITERAL two-character sequence "\\n\\n";
         paragraph K's first whitespace-delimited token must equal W)
    at least N placeholders represented by square brackets
    at the end of your response ... postscript starting with P.P.S.
    exactly N bullet points / at least N bullet points
    words with all capital letters should appear less/more than/at least/exactly N times
        (counts whitespace-delimited tokens w where w.isupper() is True)
    all lowercase letters / no capital letters
    refrain from the use of any commas / no commas
    Include keywords ['a', 'b'] / Do not include keywords ['a', 'b']
    Highlight at least N sections ... markdown, i.e. *highlighted section*
    Wrap your entire response with double quotation marks
    title wrapped in double angular brackets
    Finish your response with this exact phrase <P>. No other words should follow
    Write ... to `answer.md` (answer file name check)

All-caps rule: a standalone token such as "A", "P.S." or "P.P.S." has
word.isupper() == True and is counted; a required postscript keeps the
literal prefix but glues its first word to it with no space
("P.P.S.This ..." or "P.P.S.book ...") so the whitespace token contains
lowercase letters. The glued first word must itself contain a lowercase
letter: "P.P.S.A" and "P.P.S.I" are still isupper() True.
"words with all capital letters should appear less than 1 times" therefore
means ZERO such tokens. Do not test with a multi-letter regex such as
[A-Z]{2,} or a "length > 1" heuristic: they miss "P.P.S." and sentence-initial
"A". Also avoid sentence-initial "A"/"I", acronyms and uppercase bracket labels.

Section rule: markers are lines whose first non-space text is "Section N"
(an immediately preceding opening quotation mark is allowed, so `"Section 1`
at the start of a quoted response counts).

Postscript rule: the marker must start the last sentence or line of the LAST
'\n\n' paragraph block, so the response actually ends with the postscript and
the block count is not changed.

Closing-phrase rule: the instruction template adds its own sentence period
after the quoted phrase, so exactly one trailing sentence terminator is
dropped before the check; when the task also requires all lowercase, the
target is lowercased.

Excluded keywords are checked both as whole words and as case-insensitive
substrings, so a word that merely contains a banned keyword is reported.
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

    m = re.search(r"There should be (\d+) paragraphs?\b", task_text, re.I)
    if m:
        rules["num_paragraphs"] = int(m.group(1))

    m = re.search(
        r"Paragraph (\d+) must start with (?:the )?word ['\"]?([A-Za-z0-9_-]+)['\"]?",
        task_text,
        re.I,
    )
    if m:
        rules["nth_paragraph_first_word"] = (int(m.group(1)), m.group(2))

    m = re.search(r"postscript starting with ([A-Za-z.]+)", task_text, re.I)
    if m:
        rules["postscript_prefix"] = m.group(1)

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


def token_count(text):
    return len(re.findall(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*", text))


def keyword_hits(text, keyword):
    return len(re.findall(r"(?i)\b" + re.escape(keyword) + r"\b", text))


def substring_hits(text, keyword):
    return text.lower().count(keyword.lower())


def read_text_preserving_newlines(path):
    data = path.read_bytes()
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    return data.decode("utf-8")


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
        record(n >= rules["min_words"], "word_count", f"{n} words (need >= {rules['min_words']})")

    if "max_words_lt" in rules:
        raw = word_count(answer)
        toks = token_count(answer)
        limit = rules["max_words_lt"]
        record(
            raw < limit and toks < limit,
            "max_words",
            f"{raw} whitespace-delimited token(s) and {toks} alphanumeric word token(s); need FEWER than {limit} words under both counts",
        )

    if "min_sentences" in rules:
        term_count = len(re.findall(r"[.!?]", answer))
        segments = len([s for s in re.split(r"[.!?]+", answer) if s.strip()])
        record(
            segments >= rules["min_sentences"],
            "sentence_count",
            f"{segments} non-empty sentence segments and {term_count} terminator character(s) (need >= {rules['min_sentences']} sentences); periods inside an abbreviation add fragments, so count real sentences too",
        )

    if "min_placeholders" in rules:
        slots = re.findall(r"\[[^\[\]\n]+\]", answer)
        distinct = sorted(set(slots))
        record(
            len(distinct) >= rules["min_placeholders"],
            "placeholders",
            f"{len(distinct)} distinct bracket placeholders ({len(slots)} total) need >= {rules['min_placeholders']} distinct: {distinct}",
        )

    if "num_sections" in rules:
        n = rules["num_sections"]
        markers = [
            (m.start(), int(m.group(1)))
            for m in re.finditer(r'^[ \t]*"?[ \t]*Section[ \t]+(\d+)\b', answer, re.M)
        ]
        nums = [num for _, num in markers]
        ok = len(nums) == n and nums == list(range(1, n + 1))
        record(
            ok,
            "sections",
            f'line-start section markers found {nums} (need exactly Section 1..Section {n} in order, each on its own line; a leading opening quotation mark `"Section 1` on the first line counts); keep markers inside a paragraph block, never before a required paragraph-1 opening word',
        )

    if "num_paragraphs" in rules:
        n = rules["num_paragraphs"]
        cr = answer.count("\r")
        record(
            cr == 0,
            "line_endings",
            f"{cr} carriage-return character(s); the paragraph separator must be the literal two-character sequence '\\n\\n' (write LF line endings)",
        )
        paras = answer.split("\n\n")
        record(
            len(paras) == n,
            "paragraph_count",
            f"{len(paras)} block(s) when split on the literal '\\n\\n' (need exactly {n}); blank lines inside a block would add paragraphs",
        )

    if "nth_paragraph_first_word" in rules:
        idx, word = rules["nth_paragraph_first_word"]
        paras = answer.split("\n\n")
        if len(paras) >= idx:
            block = paras[idx - 1]
            toks = block.split()
            first = toks[0] if toks else ""
            ok = first == word
            detail = (
                f"paragraph {idx} is the literal whole block before the next '\\n\\n'; "
                f"first whitespace token is {first!r} (need {word!r}); block starts {block[:70]!r}"
            )
            if not ok:
                detail += (
                    f" -- paragraph {idx} must begin with {word!r} as its exact first "
                    "whitespace token; nothing (heading, title, section marker, quote or punctuation) may come before it"
                )
            record(ok, "nth_paragraph_first_word", detail)
        else:
            record(
                False,
                "nth_paragraph_first_word",
                f"only {len(paras)} '\\n\\n'-separated block(s); need paragraph {idx}",
            )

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
                    " -- standalone tokens such as 'A', 'I', 'P.S.', 'P.P.S.' and "
                    "acronyms also have word.isupper() True; reduce uppercase tokens or "
                    "glue a required prefix to its next word so the token contains lowercase "
                    "letters (e.g. 'P.P.S.This ...' or 'P.P.S.book ...'); the glued word must "
                    "contain a lowercase letter, since 'P.P.S.A' and 'P.P.S.I' are still isupper() True"
                )
            else:
                detail += (
                    " -- add more all-uppercase whitespace tokens (e.g. PLAN, FIRST, "
                    "SECOND); a token counts only when every cased letter is uppercase"
                )
        record(ok, "capital_word_frequency", detail)

    if "letter_min" in rules:
        letter, n = rules["letter_min"]
        exact = answer.count(letter)
        ci = answer.lower().count(letter.lower())
        record(
            exact >= n,
            f"letter_min[{letter}]",
            f"{exact} lowercase {letter!r} occurrence(s) (need >= {n}); case-insensitive count {ci}",
        )

    if "bullet_count" in rules:
        mode, n = rules["bullet_count"]
        raw_lines = [ln for ln in answer.splitlines() if re.match(r"^\s*\*", ln)]
        bullet_lines = [ln for ln in answer.splitlines() if re.match(r"^\s*\*\s+\S", ln)]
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

    if "postscript_prefix" in rules:
        prefix = rules["postscript_prefix"]
        stripped = answer.rstrip()
        nonempty = [ln for ln in stripped.splitlines() if ln.strip()]
        last_line = nonempty[-1].lstrip() if nonempty else ""
        blocks = stripped.split("\n\n")
        last_block = blocks[-1] if blocks else ""
        at_end = bool(prefix) and last_line.startswith(prefix)
        if not at_end and prefix:
            at_end = bool(
                re.search(
                    r"(?:^|[.!?]\s+)" + re.escape(prefix),
                    last_block,
                    re.M,
                )
            )
        record(
            at_end,
            "postscript",
            f"prefix {prefix!r}; last non-empty line {last_line[:70]!r}; last block starts {last_block[:70]!r}; the response must end with a postscript starting with {prefix!r} inside the last '\\n\\n' block (glue the first word to the prefix with no space, e.g. {prefix}.This ... or {prefix}.book ...; the glued word must contain a lowercase letter)",
        )

    if rules.get("lowercase"):
        caps = [(i, ch) for i, ch in enumerate(answer) if ch.isupper()]
        shown = ", ".join(f"{ch!r}@{i}" for i, ch in caps[:12])
        detail = "no uppercase letters" if not caps else f"{len(caps)} uppercase letter(s): {shown}"
        if caps:
            detail += " -- lowercase the whole response, including any required closing phrase or title"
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
            f"(need {need}; both whole-word and substring counts must satisfy it, so avoid words containing {word!r} too)",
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
        stripped = answer.strip()
        scope = stripped
        scope_name = "whole file"
        if (
            rules.get("wrap_quotes")
            and len(stripped) >= 2
            and stripped.startswith('"')
            and stripped.endswith('"')
        ):
            scope = stripped[1:-1]
            scope_name = "inner response (outer double-quote wrapper removed)"
        ok = bool(target) and scope.rstrip().endswith(target)
        tail = scope.rstrip()[-80:]
        detail = (
            f"target {target!r}; checked on {scope_name}; "
            f"case_sensitive={ok}; tail {tail!r}"
        )
        if "end_phrase_raw" in rules:
            detail += (
                f"; task printed {rules['end_phrase_raw']!r} "
                "(template period and case rule applied)"
            )
        if not ok:
            detail += (
                " -- the closing phrase must be the last text, lowercased when the "
                "response must be all lowercase; if the response is wrapped in double "
                "quotes the closing quote follows the phrase's final punctuation"
            )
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

    task_text = read_text_preserving_newlines(task_path)
    answer = read_text_preserving_newlines(answer_path)
    rules = parse_task(task_text)

    if not rules or all(v in (False, []) for v in rules.values()):
        print("ERROR: no recognizable constraints extracted from the task text", file=sys.stderr)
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
