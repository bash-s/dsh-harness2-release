#!/usr/bin/env python3
"""Mechanically verify explicit text-format constraints on a delivered file.

Usage:
    python check_text_constraints.py FILE [options]

Options:
    --paragraphs N              require exactly N paragraphs
    --separator blank|asterisks paragraph separator: blank = two newlines
                                (\\n\\n), asterisks = *** (default: blank)
    --first-word N=WORD         paragraph N (1-based) must start with WORD as
                                its exact first whitespace-delimited token;
                                repeatable
    --min-words N               minimum whitespace-delimited word count
    --max-words N               maximum whitespace-delimited word count
    --contains TEXT             file must contain TEXT (case-sensitive,
                                repeatable)
    --forbidden TEXT            file must not contain TEXT (case-sensitive,
                                repeatable)

Output: one PASS/FAIL line per check with the observed value, then a summary.
Exit status: 0 if every check passes, 1 if any check fails, 2 for bad arguments
or an unreadable file. The file is only read, never modified.
"""

import argparse
import sys


def parse_first_word(spec):
    if "=" not in spec:
        raise ValueError(f"expected N=WORD, got {spec!r}")
    n_text, word = spec.split("=", 1)
    try:
        n = int(n_text)
    except ValueError:
        raise ValueError(f"paragraph number is not an integer in {spec!r}")
    if n < 1 or not word:
        raise ValueError(f"expected N>=1 and a non-empty WORD in {spec!r}")
    return n, word


def main():
    parser = argparse.ArgumentParser(
        description="Check a delivered text file against explicit format constraints."
    )
    parser.add_argument("file", help="delivered file to read and check")
    parser.add_argument("--paragraphs", type=int, default=None,
                        help="required paragraph count")
    parser.add_argument("--separator", choices=["blank", "asterisks"],
                        default="blank",
                        help="paragraph separator: blank = two newlines, "
                             "asterisks = *** (default: blank)")
    parser.add_argument("--first-word", action="append", default=[],
                        metavar="N=WORD",
                        help="paragraph N (1-based) must start with WORD as "
                             "its exact first token; repeatable")
    parser.add_argument("--min-words", type=int, default=None)
    parser.add_argument("--max-words", type=int, default=None)
    parser.add_argument("--contains", action="append", default=[],
                        metavar="TEXT", help="required substring; repeatable")
    parser.add_argument("--forbidden", action="append", default=[],
                        metavar="TEXT", help="forbidden substring; repeatable")
    args = parser.parse_args()

    try:
        specs = [parse_first_word(s) for s in args.first_word]
    except ValueError as exc:
        print(f"BAD ARGUMENT --first-word: {exc}", file=sys.stderr)
        return 2

    try:
        with open(args.file, "r", encoding="utf-8-sig") as handle:
            raw = handle.read()
    except OSError as exc:
        print(f"FAIL read file: {exc}")
        return 1

    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    results = []

    def record(ok, name, detail):
        results.append(ok)
        print(("PASS " if ok else "FAIL ") + name + ": " + detail)

    # Build the paragraph list according to the separator the task names.
    if args.separator == "blank":
        if text.startswith("\n"):
            record(False, "paragraph structure",
                   "file begins with a blank line; an empty first paragraph is counted")
        trailing_newlines = len(text) - len(text.rstrip("\n"))
        trimmed = text.rstrip("\n")
        if trailing_newlines > 1:
            record(False, "paragraph structure",
                   f"file ends with {trailing_newlines} newlines; an extra blank "
                   "line creates an empty trailing paragraph")
        if "\n\n\n" in trimmed:
            index = trimmed.find("\n\n\n")
            record(False, "paragraph structure",
                   f"more than two consecutive newlines near character {index}; "
                   "separate paragraphs with exactly one blank line")
        parts = trimmed.split("\n\n")
    else:
        trimmed = text.strip("\n")
        if "****" in trimmed:
            record(False, "paragraph structure",
                   "found more than three consecutive asterisks")
        parts = trimmed.split("***")

    if args.paragraphs is not None:
        empty = [i + 1 for i, part in enumerate(parts) if not part.strip()]
        ok = len(parts) == args.paragraphs and not empty
        detail = f"expected {args.paragraphs}; found {len(parts)}"
        if empty:
            detail += f"; empty paragraph block(s) at position(s) {empty}"
        record(ok, "paragraph count", detail)

    for n, word in specs:
        if n > len(parts):
            record(False, f"paragraph {n} first word",
                   f"expected exact first token '{word}'; paragraph {n} does not "
                   f"exist (found {len(parts)} paragraphs)")
            continue
        tokens = parts[n - 1].strip().split()
        actual = tokens[0] if tokens else ""
        ok = actual == word
        detail = f"expected exact first token '{word}'; observed '{actual}'"
        if not ok and actual.rstrip(".,;:!?\"'`()[]") == word:
            detail += (f" (punctuation is attached to the required word; write "
                       f"'{word}' followed by a space)")
        record(ok, f"paragraph {n} first word", detail)

    if args.min_words is not None or args.max_words is not None:
        count = len(text.split())
        if args.min_words is not None:
            record(count >= args.min_words, "minimum word count",
                   f"expected >= {args.min_words}; observed {count}")
        if args.max_words is not None:
            record(count <= args.max_words, "maximum word count",
                   f"expected <= {args.max_words}; observed {count}")

    for needle in args.contains:
        count = text.count(needle)
        record(count > 0, "required text",
               f"expected text {needle!r}; observed {count} occurrence(s)")

    for needle in args.forbidden:
        count = text.count(needle)
        record(count == 0, "forbidden text",
               f"forbids text {needle!r}; observed {count} occurrence(s)")

    if not results:
        print("No constraints given; nothing checked.")
        return 0

    passed = sum(results)
    total = len(results)
    if passed == total:
        print(f"ALL CHECKS PASSED ({passed}/{total})")
        return 0
    print(f"FAILED {total - passed} of {total} check(s)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
