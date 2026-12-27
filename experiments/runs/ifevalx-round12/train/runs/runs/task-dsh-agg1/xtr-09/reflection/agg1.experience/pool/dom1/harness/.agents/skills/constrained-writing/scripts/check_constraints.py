#!/usr/bin/env python3
"""Check a saved answer against the explicit constraints stated in a task file.

Usage:
    python .agents/skills/constrained-writing/scripts/check_constraints.py [answer.md] [--task TASK.md]

Outputs the parsed rules, one PASS/FAIL line per rule, and exits 0 only when
every extracted check passes (1 when any check fails, 2 when an input file is
missing or the task text yields no recognizable rule).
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

    m = re.search(
        r"the letter ['\"]?([A-Za-z])['\"]? should appear at least (\d+) times?",
        task_text,
        re.I,
    )
    if m:
        rules["letter_min"] = (m.group(1), int(m.group(2)))

    m = re.search(
        r"the word ['\"]?([A-Za-z]+)['\"]? should appear at least (\d+) times?",
        task_text,
        re.I,
    )
    if m:
        rules["word_min"] = (m.group(1), int(m.group(2)))

    m = re.search(r"There should be (\d+) paragraphs?\b", task_text, re.I)
    if m:
        rules["num_paragraphs"] = int(m.group(1))

    m = re.search(
        r"Paragraph (\d+) must start with (?:the )?word ['\"]?([A-Za-z]+)['\"]?",
        task_text,
        re.I,
    )
    if m:
        rules["paragraph_first_word"] = (int(m.group(1)), m.group(2))

    m = re.search(r"must have (\d+) sections?\b", task_text, re.I)
    if m:
        rules["num_sections"] = int(m.group(1))

    m = re.search(r"(exactly|at least) (\d+) bullet points?\b", task_text, re.I)
    if m:
        rules["bullet_mode"] = m.group(1).lower()
        rules["bullet_count"] = int(m.group(2))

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

    m = re.search(r"(?<!not )include keywords\s*\[(.*?)\]", task_text, re.I)
    if m:
        rules["include_keywords"] = re.findall(r"'([^']*)'", m.group(1))

    m = re.search(r"Do not include keywords\s*\[(.*?)\]", task_text, re.I)
    if m:
        rules["exclude_keywords"] = re.findall(r"'([^']*)'", m.group(1))

    m = re.search(
        r"words with all capital letters should appear less than (\d+) times?",
        task_text,
        re.I,
    )
    if m:
        rules["max_upper_words"] = int(m.group(1))

    m = re.search(
        r"postscript starting with ([A-Za-z]+(?:\.[A-Za-z]+)*\.?)",
        task_text,
        re.I,
    )
    if m:
        rules["postscript_prefix"] = m.group(1)

    m = re.search(
        r"this exact phrase (.*?)\s*No other words should follow",
        task_text,
        re.I | re.S,
    )
    if m:
        raw = m.group(1).strip()
        phrase = raw[:-1] if raw and raw[-1] in ".?!" else raw
        if rules.get("lowercase"):
            phrase = phrase.lower()
        rules["end_phrase_raw"] = raw
        rules["end_phrase"] = phrase

    return rules


def keyword_hits(text, keyword):
    return len(re.findall(r"(?i)\b" + re.escape(keyword) + r"\b", text))


def substring_hits(text, keyword):
    return text.lower().count(keyword.lower())


def upper_word_count(text):
    return sum(1 for word in text.split() if word.isupper())


def run_checks(answer, rules):
    lines = []
    failed = 0

    def record(ok, name, detail):
        nonlocal failed
        if not ok:
            failed += 1
        lines.append(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")

    if "min_words" in rules:
        n = len(answer.split())
        record(n >= rules["min_words"], "word_count", f"{n} words (need >= {rules['min_words']})")

    if "min_sentences" in rules:
        segments = [s for s in re.split(r"[.!?]+", answer) if s.strip()]
        record(
            len(segments) >= rules["min_sentences"],
            "sentence_count",
            f"{len(segments)} non-empty sentence segments (need >= {rules['min_sentences']})",
        )

    if "min_placeholders" in rules:
        slots = re.findall(r"\[[^\[\]\n]+\]", answer)
        distinct = set(slots)
        record(
            len(slots) >= rules["min_placeholders"]
            and len(distinct) >= rules["min_placeholders"],
            "placeholders",
            f"{len(distinct)} distinct ({len(slots)} total), need >= {rules['min_placeholders']} distinct",
        )

    if "letter_min" in rules:
        letter, minimum = rules["letter_min"]
        low = answer.count(letter.lower())
        anycase = len(re.findall(re.escape(letter), answer, re.I))
        record(
            low >= minimum,
            "letter_min",
            f"lowercase {letter!r}={low}, any-case={anycase} (need lowercase >= {minimum})",
        )

    if "word_min" in rules:
        word, minimum = rules["word_min"]
        n = keyword_hits(answer, word)
        record(n >= minimum, f"word_min[{word}]", f"{n} whole-word occurrence(s) (need >= {minimum})")

    if "num_paragraphs" in rules:
        blocks = answer.split("\n\n")
        record(
            len(blocks) == rules["num_paragraphs"],
            "num_paragraphs",
            f"{len(blocks)} '\\n\\n'-separated block(s) (need exactly {rules['num_paragraphs']}); first tokens={[b.split()[0] if b.split() else '' for b in blocks]}",
        )

    if "paragraph_first_word" in rules:
        idx, word = rules["paragraph_first_word"]
        blocks = answer.split("\n\n")
        if len(blocks) < idx:
            record(False, "paragraph_first_word", f"only {len(blocks)} paragraph(s), need paragraph {idx}")
        else:
            block = blocks[idx - 1].lstrip()
            tokens = block.split()
            first = tokens[0] if tokens else ""
            record(
                first == word,
                "paragraph_first_word",
                f"paragraph {idx} starts with {first!r} (need exact first token {word!r})",
            )

    if "num_sections" in rules:
        markers = re.findall(r"(?m)^\s*Section\s+(\d+)\b", answer)
        expected = [str(i) for i in range(1, rules["num_sections"] + 1)]
        record(
            markers == expected,
            "sections",
            f"line-start Section markers={markers} (need {expected})",
        )

    if "bullet_count" in rules:
        bullets = re.findall(r"(?m)^\s*\*\s+\S.*$", answer)
        n = len(bullets)
        want = rules["bullet_count"]
        ok = (n == want) if rules.get("bullet_mode") == "exactly" else (n >= want)
        record(ok, "bullet_points", f"{n} '* ' bullet line(s) (need {rules.get('bullet_mode')} {want})")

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

    if "max_upper_words" in rules:
        n = upper_word_count(answer)
        limit = rules["max_upper_words"]
        upper_tokens = [w for w in answer.split() if w.isupper()]
        record(
            n < limit,
            "all_caps_words",
            f"{n} all-caps token(s) {upper_tokens[:10]} (need < {limit})",
        )

    if "postscript_prefix" in rules:
        prefix = rules["postscript_prefix"]
        nonempty = [ln.strip() for ln in answer.splitlines() if ln.strip()]
        last = nonempty[-1] if nonempty else ""
        record(
            last.startswith(prefix),
            "postscript",
            f"last line starts {last[:40]!r}; startswith({prefix!r})={last.startswith(prefix)}",
        )

    if "end_phrase" in rules:
        target = rules["end_phrase"]
        tail = answer.rstrip()[-80:]
        ok = answer.rstrip().endswith(target)
        record(ok, "end_phrase", f"target {target!r}; file tail {tail!r}")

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
        if task_path is None:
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
