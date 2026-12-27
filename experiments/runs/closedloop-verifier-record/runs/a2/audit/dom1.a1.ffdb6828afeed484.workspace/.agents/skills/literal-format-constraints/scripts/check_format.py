#!/usr/bin/env python3
"""Check literal format constraints on a text deliverable.

Usage:
  python check_format.py FILE [--paragraphs N] [--nth K]
                             [--first-word WORD] [--last-word WORD]
                             [--min-words N] [--max-words N]

Checks are literal:
  * --paragraphs counts blocks from text.split("\\n\\n").
  * --nth K --first-word/--last-word compares the K-th 1-based paragraph's
    whitespace-delimited first/last token for EXACT equality with WORD
    (attached punctuation such as "Summary:" does not match "Summary").
  * --min-words/--max-words counts whitespace-delimited tokens in the whole file.
Exit code 0 = all checks pass, 1 = at least one failed.
"""
import argparse
import sys
from pathlib import Path

PUNCT = ".,;:!?\"'`*_()[]{}"


def main() -> int:
    ap = argparse.ArgumentParser(description="Literal format checker")
    ap.add_argument("file")
    ap.add_argument("--paragraphs", type=int, help="required number of paragraphs (split on \\n\\n)")
    ap.add_argument("--nth", type=int, help="1-based paragraph position for word anchors")
    ap.add_argument("--first-word", dest="first_word", help="word the Nth paragraph must start with")
    ap.add_argument("--last-word", dest="last_word", help="word the Nth paragraph must end with")
    ap.add_argument("--min-words", dest="min_words", type=int, help="minimum total word count")
    ap.add_argument("--max-words", dest="max_words", type=int, help="maximum total word count")
    args = ap.parse_args()

    path = Path(args.file)
    if not path.is_file():
        print(f"FAIL  file not found: {args.file}")
        return 1

    text = path.read_bytes().decode("utf-8-sig")
    failures = 0

    def report(ok: bool, label: str, detail: str) -> None:
        nonlocal failures
        print(f"{'PASS' if ok else 'FAIL'}  {label}: {detail}")
        if not ok:
            failures += 1

    if "\r" in text:
        report(False, "line endings", "CR (\\r) present; literal \\n\\n splitting will see the wrong paragraph count. Save as LF only.")
    else:
        report(True, "line endings", "LF only")

    paragraphs = text.split("\n\n")
    if args.paragraphs is not None:
        count = len(paragraphs)
        report(count == args.paragraphs, "paragraph count",
               f"observed {count}, required {args.paragraphs} (split on literal \\n\\n)")
        for i, p in enumerate(paragraphs, 1):
            head = p.strip().replace("\n", " ")[:60]
            empty = " [EMPTY]" if not p.strip() else ""
            print(f"      para {i}: {head!r}{empty}")

    if args.nth is not None and (args.first_word is not None or args.last_word is not None):
        k = args.nth
        if not (1 <= k <= len(paragraphs)):
            report(False, f"paragraph {k}", f"does not exist; file has {len(paragraphs)} paragraphs")
        else:
            para = paragraphs[k - 1]
            tokens = para.split()
            if not tokens:
                report(False, f"paragraph {k}", "is empty")
            else:
                if args.first_word is not None:
                    observed = tokens[0]
                    ok = observed == args.first_word
                    detail = f"observed {observed!r}, required {args.first_word!r}"
                    if not ok and observed.rstrip(PUNCT) == args.first_word:
                        detail += " -- punctuation is attached to the required word; make it a bare token"
                    report(ok, f"paragraph {k} first word", detail)
                if args.last_word is not None:
                    observed = tokens[-1]
                    ok = observed == args.last_word
                    detail = f"observed {observed!r}, required {args.last_word!r}"
                    if not ok and observed.rstrip(PUNCT) == args.last_word:
                        detail += " -- punctuation is attached to the required word; make it a bare token"
                    report(ok, f"paragraph {k} last word", detail)

    if args.min_words is not None or args.max_words is not None:
        n_words = len(text.split())
        if args.min_words is not None:
            report(n_words >= args.min_words, "min words", f"observed {n_words}, required >= {args.min_words}")
        if args.max_words is not None:
            report(n_words <= args.max_words, "max words", f"observed {n_words}, required <= {args.max_words}")

    if failures:
        print(f"\n{failures} check(s) FAILED")
        return 1
    print("\nAll checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
