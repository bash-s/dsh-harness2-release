#!/usr/bin/env python3
"""Deterministic checker for text deliverables with exact format constraints.

Usage:
  python check_deliverable.py FILE [--paragraphs N] [--sep SEP]
                                  [--starts-with INDEX:TEXT ...]

Checks:
  * file exists, is non-empty, decodes as UTF-8
  * when --paragraphs is given: LF-only line endings, body.split(SEP) yields exactly N
    non-empty paragraphs, and SEP occurs only as the paragraph separator (no triple
    newlines, no stray newline at a paragraph boundary)
  * each --starts-with INDEX:TEXT: paragraph INDEX (1-based) begins with TEXT and the
    next character is not alphanumeric (TEXT is a whole word, not a prefix of a longer word)

Exit codes:
  0  all requested checks passed
  1  at least one format check failed
  2  bad usage or unreadable/undecodable file
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def parse_start(spec: str):
    if ":" not in spec:
        raise argparse.ArgumentTypeError("use INDEX:TEXT, e.g. 2:President")
    idx, text = spec.split(":", 1)
    try:
        i = int(idx)
    except ValueError:
        raise argparse.ArgumentTypeError(f"paragraph index is not an integer: {idx!r}")
    if i < 1:
        raise argparse.ArgumentTypeError(f"paragraph index must be >= 1: {i}")
    if not text:
        raise argparse.ArgumentTypeError("TEXT after ':' must not be empty")
    return i, text


def decode_sep(value: str) -> str:
    return (
        value.replace("\\r", "\r")
        .replace("\\n", "\n")
        .replace("\\t", "\t")
    )


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="Check exact format constraints of a text deliverable file."
    )
    ap.add_argument("file", help="path to the saved deliverable")
    ap.add_argument(
        "--paragraphs",
        type=int,
        default=None,
        help="expected number of paragraphs separated by --sep",
    )
    ap.add_argument(
        "--sep",
        default="\\n\\n",
        help="paragraph separator, default '\\n\\n' (escaped forms accepted)",
    )
    ap.add_argument(
        "--starts-with",
        action="append",
        type=parse_start,
        default=[],
        metavar="INDEX:TEXT",
        help="paragraph INDEX (1-based) must start with TEXT as a whole word; repeatable",
    )
    args = ap.parse_args(argv)

    if args.paragraphs is not None and args.paragraphs < 1:
        print(f"ERROR: --paragraphs must be >= 1, got {args.paragraphs}", file=sys.stderr)
        return 2

    sep = decode_sep(args.sep)
    if not sep:
        print("ERROR: --sep must not be empty", file=sys.stderr)
        return 2

    path = Path(args.file)
    if not path.is_file():
        print(f"ERROR: file not found: {path}", file=sys.stderr)
        return 2
    try:
        raw = path.read_bytes()
    except OSError as exc:
        print(f"ERROR: cannot read {path}: {exc}", file=sys.stderr)
        return 2
    if not raw.strip():
        print(f"FAIL empty file: {path}")
        return 1
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        print(f"ERROR: {path} is not valid UTF-8: {exc}", file=sys.stderr)
        return 2

    failures = 0
    warnings = 0

    def report(ok: bool, label: str, detail: str = "") -> None:
        nonlocal failures
        suffix = f" — {detail}" if detail else ""
        if ok:
            print(f"PASS {label}{suffix}")
        else:
            print(f"FAIL {label}{suffix}")
            failures += 1

    def warn(ok: bool, label: str, detail: str = "") -> None:
        nonlocal warnings
        suffix = f" — {detail}" if detail else ""
        if ok:
            print(f"PASS {label}")
        else:
            print(f"WARN {label}{suffix}")
            warnings += 1

    crlf = raw.count(b"\r\n")
    lone_cr = raw.count(b"\r") - crlf
    lf_ok = crlf == 0 and lone_cr == 0
    nl_label = "line endings LF only (needed for literal \\n\\n separators)"
    detail_nl = f"found CRLF={crlf}, lone CR={lone_cr}"
    if args.paragraphs is not None:
        report(lf_ok, nl_label, detail_nl)
    else:
        warn(lf_ok, nl_label, detail_nl)

    norm = text.replace("\r\n", "\n").replace("\r", "\n")
    leading = len(norm) - len(norm.lstrip("\n"))
    trailing = len(norm) - len(norm.rstrip("\n"))
    body = norm.strip("\n")
    paras = body.split(sep)

    if args.paragraphs is not None:
        preview = "; ".join(
            f"[{i + 1}] {q[:30]!r}" for i, q in enumerate(paras)
        )
        report(
            len(paras) == args.paragraphs,
            f"paragraph count == {args.paragraphs} (separator {sep!r})",
            f"found {len(paras)}" + (f": {preview}" if preview else ""),
        )

        bad_sep = []
        if sep == "\n\n" and "\n\n\n" in body:
            bad_sep.append("triple newline (\\n\\n\\n)")
        empties = [i + 1 for i, q in enumerate(paras) if q == ""]
        if empties:
            bad_sep.append(f"empty paragraph(s) at {empties}")
        boundary = [
            i + 1
            for i, q in enumerate(paras)
            if q.startswith("\n") or q.endswith("\n")
        ]
        if boundary:
            bad_sep.append(f"stray newline at boundary of paragraph(s) {boundary}")
        report(
            not bad_sep,
            f"separators are exactly {sep!r}",
            "; ".join(bad_sep) if bad_sep else "no triple newlines or empty paragraphs",
        )

        for i, q in enumerate(paras):
            first_line = q.split("\n", 1)[0]
            print(f"  para {i + 1}: {first_line[:70]!r}")

        warn(leading == 0, "no leading blank line", f"{leading} leading newline(s)")
        warn(
            trailing <= 1,
            "at most one trailing newline",
            f"{trailing} trailing newline(s)",
        )

    if args.starts_with:
        for idx, expected in args.starts_with:
            if idx > len(paras):
                report(
                    False,
                    f"paragraph {idx} starts with word {expected!r}",
                    f"file has only {len(paras)} paragraph(s)",
                )
                continue
            q = paras[idx - 1]
            ok = q.startswith(expected) and (
                len(q) == len(expected) or not q[len(expected)].isalnum()
            )
            report(
                ok,
                f"paragraph {idx} starts with word {expected!r}",
                f"begins {q[:40]!r}",
            )

    if failures:
        print(f"RESULT: FAIL ({failures} failed check(s) in {path})")
        return 1
    note = f", {warnings} warning(s)" if warnings else ""
    print(f"RESULT: PASS ({path}{note})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
