#!/usr/bin/env python3
"""Normalize a CSV file as specified in SPEC.md."""

import csv
import json
import re
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext

ID_RE = re.compile(r"[A-Z]{2}-[0-9]{3}")
SCORE_RE = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
NAME_WS_RE = re.compile(r"[ \t]+")
QUANT = Decimal("0.01")


def parse_score(text):
    """Return the rounded Decimal for a valid score string, or None if invalid."""
    s = text.strip()
    if not SCORE_RE.fullmatch(s):
        return None
    try:
        value = Decimal(s)
    except (InvalidOperation, ValueError):
        return None
    if not value.is_finite():
        return None
    try:
        adjusted = value.adjusted() if value != 0 else 0
        precision = max(60, len(s) + 50, adjusted + 10)
        with localcontext() as ctx:
            ctx.prec = precision
            rounded = value.quantize(QUANT, rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError, OverflowError):
        return None
    if rounded == 0:
        rounded = Decimal("0.0")
    return rounded


def normalize_row(row):
    """Return a normalized row dict, or None if the row is invalid."""
    if len(row) != 5:
        return None
    raw_id, raw_name, raw_email, raw_score, raw_tags = row

    ident = raw_id.strip()
    if not ID_RE.fullmatch(ident):
        return None

    name = NAME_WS_RE.sub(" ", raw_name.strip())
    if not name:
        return None

    email = raw_email.strip().lower()
    if email.count("@") != 1:
        return None
    local, domain = email.split("@")
    if not local or not domain:
        return None
    if "." not in domain:
        return None
    if any(ch.isspace() for ch in domain):
        return None

    score = parse_score(raw_score)
    if score is None:
        return None

    tags = []
    seen = set()
    for piece in raw_tags.split(";"):
        tag = piece.strip().lower()
        if not tag or tag in seen:
            continue
        seen.add(tag)
        tags.append(tag)
    tags.sort()
    tags_text = "|".join(tags)

    return {
        "id": ident,
        "name": name,
        "email": email,
        "score": score,
        "tags": tags_text,
    }


def build_output(records, skipped_invalid, dropped_duplicates):
    parts = []
    for record in records:
        fields = [
            '"id":' + json.dumps(record["id"], ensure_ascii=False),
            '"name":' + json.dumps(record["name"], ensure_ascii=False),
            '"email":' + json.dumps(record["email"], ensure_ascii=False),
            '"score":' + format(record["score"], "f"),
            '"tags":' + json.dumps(record["tags"], ensure_ascii=False),
        ]
        parts.append("{" + ",".join(fields) + "}")
    return (
        '{"records":['
        + ",".join(parts)
        + '],"skipped_invalid":'
        + str(skipped_invalid)
        + ',"dropped_duplicates":'
        + str(dropped_duplicates)
        + "}"
    )


def main(argv):
    if len(argv) != 2:
        sys.stderr.write("usage: normalize.py <input_csv> <output_json>\n")
        return 2
    input_path, output_path = argv

    records_by_id = {}
    skipped_invalid = 0
    dropped_duplicates = 0

    with open(input_path, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        header_seen = False
        for row in reader:
            is_blank = len(row) == 0 or (len(row) == 1 and row[0].strip() == "")
            if is_blank:
                continue
            if not header_seen:
                header_seen = True
                continue
            try:
                record = normalize_row(row)
            except Exception:
                record = None
            if record is None:
                skipped_invalid += 1
                continue
            ident = record["id"]
            existing = records_by_id.get(ident)
            if existing is None:
                records_by_id[ident] = record
            else:
                dropped_duplicates += 1
                if record["score"] >= existing["score"]:
                    records_by_id[ident] = record

    ordered = [records_by_id[key] for key in sorted(records_by_id)]
    output_text = build_output(ordered, skipped_invalid, dropped_duplicates)
    with open(output_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(output_text)
        handle.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
