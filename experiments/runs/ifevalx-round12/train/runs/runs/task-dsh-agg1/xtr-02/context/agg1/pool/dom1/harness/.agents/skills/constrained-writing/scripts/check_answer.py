#!/usr/bin/env python3
"""Check a saved response file against explicit task constraints.

Usage example:
    python check_answer.py answer.md --lowercase --no-commas \
        --min-words 300 --min-sentences 20 \
        --require forest --require kettle \
        --forbid example --forbid mind \
        --min-count unicorn=6 --min-placeholders 5 \
        --title-double-angle --end "thanks for reading."

Prints one PASS/FAIL line per check and exits 1 if any check fails.
Only ASCII output is printed.
"""

import argparse
import re
import sys


def strip_text(s):
    return s.strip()


def upper_chars(s):
    return [(i, c) for i, c in enumerate(s) if c.isupper()]


def whole_word_count(text, word):
    pat = r"(?i)(?<![A-Za-z0-9_])" + re.escape(word) + r"(?![A-Za-z0-9_])"
    return len(re.findall(pat, text))


def sentence_count(text):
    # Collapse runs such as ".." and "..." into one terminal group.
    return len(re.findall(r"[.!?]+(?=\s|$)", text))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--lowercase", action="store_true")
    ap.add_argument("--no-commas", action="store_true")
    ap.add_argument("--min-words", type=int)
    ap.add_argument("--min-sentences", type=int)
    ap.add_argument("--min-placeholders", type=int)
    ap.add_argument("--title-double-angle", action="store_true")
    ap.add_argument("--end")
    ap.add_argument("--require", action="append", default=[])
    ap.add_argument("--forbid", action="append", default=[])
    ap.add_argument("--min-count", action="append", default=[], metavar="WORD=N")
    args = ap.parse_args()

    try:
        with open(args.file, "r", encoding="utf-8") as fh:
            raw = fh.read()
    except OSError as exc:
        print("FAIL open: %s" % exc)
        return 1

    text = strip_text(raw)
    failed = False

    def report(ok, label, detail=""):
        nonlocal failed
        if not ok:
            failed = True
        line = "%s %s" % ("PASS" if ok else "FAIL", label)
        if detail:
            line += " (" + detail + ")"
        print(line)

    if args.lowercase:
        ups = upper_chars(text)
        samples = " ".join("idx%d:%s" % (i, ascii(c)) for i, c in ups[:8])
        report(
            len(ups) == 0,
            "lowercase",
            "uppercase_chars=%d%s" % (len(ups), (" " + samples) if samples else ""),
        )

    if args.no_commas:
        commas = text.count(",") + text.count("\uff0c")
        report(commas == 0, "no_commas", "commas=%d" % commas)

    if args.min_words is not None:
        words = len(text.split())
        report(words >= args.min_words, "min_words", "words=%d need>=%d" % (words, args.min_words))

    if args.min_sentences is not None:
        sentences = sentence_count(text)
        report(
            sentences >= args.min_sentences,
            "min_sentences",
            "sentences=%d need>=%d" % (sentences, args.min_sentences),
        )

    if args.min_placeholders is not None:
        found = re.findall(r"\[[^\[\]]+\]", text)
        unique = sorted(set(found))
        report(
            len(unique) >= args.min_placeholders,
            "min_placeholders",
            "unique=%d total=%d need_unique>=%d" % (len(unique), len(found), args.min_placeholders),
        )

    if args.title_double_angle:
        m = re.search(r"<<[^<>]+>>", text)
        report(m is not None, "title_double_angle", "found=%s" % (ascii(m.group(0)) if m else "none"))

    for word in args.require:
        n = whole_word_count(text, word)
        report(n >= 1, "require:%s" % word, "whole_word=%d" % n)

    for word in args.forbid:
        n_whole = whole_word_count(text, word)
        n_sub = text.lower().count(word.lower())
        report(
            n_whole == 0 and n_sub == 0,
            "forbid:%s" % word,
            "whole_word=%d substring=%d" % (n_whole, n_sub),
        )

    for item in args.min_count:
        if "=" not in item:
            report(False, "min_count:%s" % item, "expected WORD=N")
            continue
        word, _, num = item.partition("=")
        try:
            need = int(num)
        except ValueError:
            report(False, "min_count:%s" % item, "bad number")
            continue
        n = whole_word_count(text, word)
        report(n >= need, "min_count:%s" % word, "count=%d need>=%d" % (n, need))

    if args.end:
        cs = text.endswith(args.end)
        ci = text.lower().endswith(args.end.lower())
        report(
            cs,
            "end_phrase",
            "case_sensitive=%s case_insensitive=%s tail=%s"
            % (cs, ci, ascii(text[-min(len(text), len(args.end) + 8):])),
        )

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
