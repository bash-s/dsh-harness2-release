#!/usr/bin/env python3
"""Deterministic checker for literal paragraph-format constraints.

Usage:
  python check_format.py FILE --paragraphs N --separator two-newlines \
      --first-word K=WORD [--first-word K=WORD ...]

Exit code 0 iff every requested check passes; 1 if any check fails; 2 if no
check was requested or the arguments are malformed.
"""
import argparse
import sys


def load_text(path):
    with open(path, "r", encoding="utf-8") as handle:
        text = handle.read()
    return text.replace("\r\n", "\n").replace("\r", "\n")


def main():
    parser = argparse.ArgumentParser(
        description="Check literal paragraph-format constraints on a file."
    )
    parser.add_argument("file")
    parser.add_argument("--paragraphs", type=int, default=None,
                        help="required exact number of paragraphs")
    parser.add_argument("--separator", choices=["two-newlines"], default=None,
                        help="require exactly two newlines between paragraphs")
    parser.add_argument("--first-word", action="append", default=[],
                        metavar="K=WORD",
                        help="paragraph K's first whitespace token must equal WORD")
    args = parser.parse_args()

    if args.paragraphs is None and args.separator is None and not args.first_word:
        print("NO CHECKS REQUESTED: pass --paragraphs, --separator, or --first-word",
              file=sys.stderr)
        return 2

    try:
        text = load_text(args.file)
    except OSError as exc:
        print(f"FAIL: cannot read {args.file}: {exc}")
        return 1

    # A single trailing newline is an ordinary file ending, not a separator.
    if text.endswith("\n"):
        text = text[:-1]

    results = []

    if text == "":
        results.append(("file non-empty", False, "file is empty"))
        parts = [""]
    else:
        parts = text.split("\n\n")

    if args.separator == "two-newlines":
        problems = []
        if text.startswith("\n"):
            problems.append("starts with a blank line")
        if text.endswith("\n"):
            problems.append("ends with a blank line")
        if "\n\n\n" in text:
            problems.append("contains three or more consecutive newlines")
        if any(part.strip() == "" for part in parts):
            problems.append("contains an empty paragraph")
        detail = "; ".join(problems) if problems else "exactly two newlines between paragraphs"
        results.append(("separator two-newlines", not problems, detail))

    if args.paragraphs is not None:
        count = len(parts)
        ok = count == args.paragraphs
        results.append(("paragraphs", ok,
                        f"found {count}, expected {args.paragraphs}"))

    malformed = False
    for spec in args.first_word:
        if "=" not in spec:
            results.append((f"first-word {spec}", False,
                            "malformed spec; use K=WORD"))
            malformed = True
            continue
        pos_text, word = spec.split("=", 1)
        try:
            pos = int(pos_text)
        except ValueError:
            results.append((f"first-word {spec}", False,
                            "malformed position; use K=WORD"))
            malformed = True
            continue
        if pos < 1 or pos > len(parts):
            results.append((f"first-word {pos}={word}", False,
                            f"paragraph {pos} does not exist "
                            f"(file has {len(parts)})"))
            continue
        para = parts[pos - 1].strip()
        if not para:
            results.append((f"first-word {pos}={word}", False,
                            f"paragraph {pos} is empty"))
            continue
        first = para.split()[0]
        ok = first == word
        detail = (f"first token is {first!r}, expected {word!r}; start the "
                  f"paragraph with {word!r} followed by a space")
        results.append((f"first-word {pos}={word}", ok, detail))

    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}: {name} -- {detail}")

    if malformed:
        return 2
    return 0 if all(ok for _, ok, _ in results) else 1


if __name__ == "__main__":
    sys.exit(main())
