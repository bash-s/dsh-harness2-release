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


def fail(msg):
    print("FAIL: " + msg)
    return False


def ok(msg):
    print("ok:   " + msg)
    return True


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
    ap.add_argument("--blank-line-separated", action="store_true",
                    help="require paragraphs separated by exactly one blank line")
    args = ap.parse_args()

    with open(args.file, "r", encoding="utf-8", newline="") as fh:
        raw = fh.read()

    passed = True

    if "\r" in raw:
        passed &= fail("file contains CR characters; write with LF newlines")
    stripped = raw.strip("\n")
    if stripped != stripped.strip():
        passed &= fail("file has leading/trailing blank lines")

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
            passed &= fail("paragraph count %d != required %d" % (len(paras), args.paragraphs))
            for i, p in enumerate(paras, 1):
                print("   p%d: %r" % (i, p.strip()[:60]))

    if args.sentences is not None:
        n = len([s for s in re.split(r"[.!?]+", stripped) if s.strip()])
        passed &= (ok("sentence count == %d" % n) if n == args.sentences
                   else fail("sentence count %d != required %d" % (n, args.sentences)))

    if args.words is not None:
        n = len(stripped.split())
        passed &= (ok("word count == %d" % n) if n == args.words
                   else fail("word count %d != required %d" % (n, args.words)))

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
            t = first_token(paras[0])
            passed &= (ok("first word == %r" % t) if t == args.first_word
                       else fail("first token of paragraph 1 is %r, required %r" % (t, args.first_word)))

    if args.last_first_word is not None:
        if not paras:
            passed &= fail("no paragraphs; cannot check last-paragraph first word")
        else:
            t = first_token(paras[-1])
            passed &= (ok("last paragraph first word == %r" % t) if t == args.last_first_word
                       else fail("first token of last paragraph is %r, required %r" % (t, args.last_first_word)))

    if args.last_word is not None:
        if not paras:
            passed &= fail("no paragraphs; cannot check last word")
        else:
            t = last_token(paras[-1])
            passed &= (ok("last word == %r" % t) if t == args.last_word
                       else fail("last token of last paragraph is %r, required %r" % (t, args.last_word)))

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
        t = first_token(paras[idx - 1])
        passed &= (ok("paragraph %d first word == %r" % (idx, t)) if t == word
                   else fail("first token of paragraph %d is %r, required %r" % (idx, t, word)))

    print("RESULT: %s" % ("PASS" if passed else "FAIL"))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
