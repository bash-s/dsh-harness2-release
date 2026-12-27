"""Check structural format constraints on a written answer file.

Usage:
  python check_answer.py FILE [--paragraphs N] [--first-word INDEX:WORD]...

Examples:
  python check_answer.py answer.md --paragraphs 7 --first-word -1:Summary

INDEX is 1-based; negative values count from the end (-1 = last paragraph).
WORD is compared exactly (case-sensitive) with the paragraph's first
whitespace-delimited token, so attached punctuation is part of the token.
Exit code 0 = PASS, 1 = FAIL.
"""
from __future__ import annotations

import argparse
import sys

MARK = "\n\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("file")
    ap.add_argument("--paragraphs", type=int, default=None,
                    help="required number of paragraph blocks")
    ap.add_argument("--first-word", action="append", default=[], metavar="INDEX:WORD",
                    help="paragraph whose first whitespace-delimited token must equal WORD exactly")
    ap.add_argument("--separator", default=MARK,
                    help="paragraph separator (default: two newlines)")
    args = ap.parse_args()

    raw = open(args.file, "rb").read()
    ok = True
    if b"\r" in raw:
        print("FAIL: file contains carriage return (\\r); use LF newlines only")
        ok = False
    text = raw.decode("utf-8")

    lead = text[: len(text) - len(text.lstrip("\n"))]
    trail = text[len(text.rstrip("\n")):]
    if lead:
        print(f"FAIL: file starts with {lead!r}; a leading blank line creates an empty paragraph block")
        ok = False
    if len(trail) > 1:
        print(f"FAIL: file ends with {trail!r}; more than one trailing newline creates an empty paragraph block")
        ok = False

    body = text.strip("\n")
    blocks = body.split(args.separator)
    print(f"paragraphs: {len(blocks)} (separator {args.separator!r})")
    if args.paragraphs is not None and len(blocks) != args.paragraphs:
        print(f"FAIL: expected {args.paragraphs} paragraphs, found {len(blocks)}")
        ok = False

    for i, b in enumerate(blocks, 1):
        if not b.strip():
            print(f"FAIL: paragraph {i} is empty (extra blank line inside the answer)")
            ok = False
            continue
        if b != b.strip("\n"):
            print(f"FAIL: paragraph {i} is bordered by more than two newlines; separate paragraphs with exactly one blank line")
            ok = False
        tokens = b.split()
        print(f"  [{i}] first token={tokens[0]!r}  start={b[:50]!r}")

    for spec in args.first_word:
        if ":" not in spec:
            print(f"FAIL: bad --first-word {spec!r}; expected INDEX:WORD")
            ok = False
            continue
        idx_s, word = spec.split(":", 1)
        try:
            idx = int(idx_s)
        except ValueError:
            print(f"FAIL: bad paragraph index in {spec!r}")
            ok = False
            continue
        if idx < 0:
            idx = len(blocks) + idx + 1
        if not (1 <= idx <= len(blocks)):
            print(f"FAIL: paragraph index in {spec!r} is out of range (have {len(blocks)} paragraphs)")
            ok = False
            continue
        tokens = blocks[idx - 1].split()
        token = tokens[0] if tokens else ""
        if token != word:
            print(
                f"FAIL: paragraph {idx} must start with the bare word {word!r}; found first token {token!r}. "
                "Attached punctuation is part of the token: write the word, then a space, with nothing between."
            )
            ok = False
        else:
            print(f"OK: paragraph {idx} starts with the bare word {word!r}")

    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
