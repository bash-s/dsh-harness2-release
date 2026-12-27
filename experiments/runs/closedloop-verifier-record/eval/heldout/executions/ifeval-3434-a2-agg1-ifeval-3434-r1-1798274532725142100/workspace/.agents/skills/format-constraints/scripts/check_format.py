#!/usr/bin/env python3
"""Mechanical checks for literal formatting constraints on an answer file.

Reads the file from disk and checks only what the caller asks for. Exit code 0
means every requested check passed; 1 means at least one failed (details are
printed). Paragraphs are split on an exact blank line ("\n\n"), matching the
plain `text.split("\n\n")` reading of "paragraphs separated by two new lines".
"""
import argparse
import re
import sys

PUNCT = ".,;:!?\"'`*_()[]{}"


def fail(msg):
    print("FAIL: " + msg)
    return False


def ok(msg):
    print("ok:   " + msg)
    return True


def compare_token(observed, required, label):
    detail = "%s is %r, required %r" % (label, observed, required)
    if observed == required:
        return ok("%s == %r" % (label, observed))
    if observed.rstrip(PUNCT) == required:
        detail += " -- punctuation is attached to the required word; make it a bare token"
    return fail(detail)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("file")
    ap.add_argument("--paragraphs", type=int)
    ap.add_argument("--sentences", type=int)
    ap.add_argument("--words", type=int)
    ap.add_argument("--first-word")
    ap.add_argument("--last-first-word")
    ap.add_argument("--last-word")
    ap.add_argument("--nth-paragraph-first-word", action="append", default=[],
                    help="N:WORD -- first whitespace token of paragraph N (1-based)")
    ap.add_argument("--min-words", type=int)
    ap.add_argument("--max-words", type=int)
    ap.add_argument("--blank-line-separated", action="store_true",
                    help="require paragraphs separated by exactly one blank line")
    args = ap.parse_args()

    try:
        with open(args.file, "rb") as fh:
            raw = fh.read().decode("utf-8-sig")
    except OSError as exc:
        print("FAIL: cannot read %s: %s" % (args.file, exc))
        return 1

    passed = True

    if "\r" in raw:
        passed &= fail("file contains CR characters; write with LF newlines")
    if raw.startswith("\n"):
        passed &= fail("file starts with a blank line; the first line must be paragraph 1")
    if raw.endswith("\n\n"):
        passed &= fail("file ends with a blank line; no trailing blank block")
    stripped = raw.strip("\n")
    if "\n\n\n" in stripped:
        passed &= fail("run of 3+ newlines found; separate paragraphs with exactly one blank line")
    paras = stripped.split("\n\n")
    if args.blank_line_separated and any(not p.strip() for p in paras):
        passed &= fail("empty paragraph present (more than one blank line, or edge blank line)")
    paras = [p for p in paras if p.strip()]

    if args.paragraphs is not None:
        if len(paras) == args.paragraphs:
            passed &= ok("paragraph count == %d" % len(paras))
        else:
            passed &= fail("paragraph count %d != required %d (split on literal \\n\\n)" % (len(paras), args.paragraphs))
            for i, p in enumerate(paras, 1):
                print("   p%d: %r" % (i, p.strip()[:60]))

    if args.sentences is not None:
        n = len([s for s in re.split(r"[.!?]+", stripped) if s.strip()])
        passed &= (ok("sentence count == %d" % n) if n == args.sentences
                   else fail("sentence count %d != required %d (approx: split on . ! ?)" % (n, args.sentences)))

    if args.words is not None:
        n = len(stripped.split())
        passed &= (ok("word count == %d" % n) if n == args.words
                   else fail("word count %d != required %d (whitespace tokens)" % (n, args.words)))

    if args.min_words is not None or args.max_words is not None:
        n = len(stripped.split())
        if args.min_words is not None:
            passed &= (ok("word count %d >= %d" % (n, args.min_words)) if n >= args.min_words
                       else fail("word count %d < required min %d" % (n, args.min_words)))
        if args.max_words is not None:
            passed &= (ok("word count %d <= %d" % (n, args.max_words)) if n <= args.max_words
                       else fail("word count %d > required max %d" % (n, args.max_words)))

    def first_token(p):
        toks = p.split()
        return toks[0] if toks else ""

    def last_token(p):
        toks = p.split()
        return toks[-1] if toks else ""

    if args.first_word is not None:
        if not paras:
            passed &= fail("no paragraphs; cannot check first word")
        else:
            passed &= compare_token(first_token(paras[0]), args.first_word, "first token of paragraph 1")

    if args.last_first_word is not None:
        if not paras:
            passed &= fail("no paragraphs; cannot check last-paragraph first word")
        else:
            passed &= compare_token(first_token(paras[-1]), args.last_first_word,
                                    "first token of last paragraph")

    if args.last_word is not None:
        if not paras:
            passed &= fail("no paragraphs; cannot check last word")
        else:
            passed &= compare_token(last_token(paras[-1]), args.last_word, "last token of last paragraph")

    for spec in args.nth_paragraph_first_word:
        if ":" not in spec:
            passed &= fail("bad --nth-paragraph-first-word spec %r (want N:WORD)" % spec)
            continue
        idx_s, word = spec.split(":", 1)
        try:
            idx = int(idx_s)
        except ValueError:
            passed &= fail("bad paragraph number in %r" % spec)
            continue
        if idx < 1 or idx > len(paras):
            passed &= fail("paragraph %d does not exist (file has %d)" % (idx, len(paras)))
            continue
        passed &= compare_token(first_token(paras[idx - 1]), word, "first token of paragraph %d" % idx)

    print("RESULT: %s" % ("PASS" if passed else "FAIL"))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
