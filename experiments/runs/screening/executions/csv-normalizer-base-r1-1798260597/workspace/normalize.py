#!/usr/bin/env python3
"""Normalize a CSV file into the JSON format described in SPEC.md."""

import csv
import json
import re
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext


ID_RE = re.compile(r"[A-Z]{2}-[0-9]{3}\Z")
NUMBER_RE = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)\Z")
CENT = Decimal("0.01")


def normalize_score(raw):
    """Return the rounded Decimal score, or None when the value is invalid."""
    value = raw.strip()
    if not NUMBER_RE.fullmatch(value):
        return None
    try:
        number = Decimal(value)
    except (InvalidOperation, ValueError):
        return None
    if not number.is_finite():
        return None
    digits = len(value.lstrip("+-").replace(".", "")) + 4
    try:
        with localcontext() as context:
            context.prec = max(28, digits)
            return number.quantize(CENT, rounding=ROUND_HALF_UP)
    except InvalidOperation:
        return None


def normalize_email(raw):
    email = raw.strip().lower()
    if email.count("@") != 1:
        return None
    local, domain = email.split("@")
    if not local or not domain:
        return None
    if "." not in domain:
        return None
    if any(ch.isspace() for ch in domain):
        return None
    return email


def normalize_tags(raw):
    tags = set()
    for piece in raw.split(";"):
        tag = piece.strip().lower()
        if tag:
            tags.add(tag)
    return "|".join(sorted(tags))


def normalize_row(row):
    """Return a normalized record dict, or None if the row is invalid."""
    if len(row) != 5:
        return None

    raw_id, raw_name, raw_email, raw_score, raw_tags = row

    row_id = raw_id.strip()
    if not ID_RE.fullmatch(row_id):
        return None

    name = re.sub(r"[ \t]+", " ", raw_name.strip())
    if not name:
        return None

    email = normalize_email(raw_email)
    if email is None:
        return None

    score = normalize_score(raw_score)
    if score is None:
        return None

    tags = normalize_tags(raw_tags)

    return {
        "id": row_id,
        "name": name,
        "email": email,
        "score": score,
        "tags": tags,
    }


def is_blank_row(row):
    return len(row) == 0 or (len(row) == 1 and row[0].strip() == "")


def format_score(value):
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    if text in ("", "-0"):
        text = "0"
    return text


def main(argv):
    if len(argv) != 3:
        return 2

    input_path, output_path = argv[1], argv[2]

    records_by_id = {}
    skipped_invalid = 0
    dropped_duplicates = 0

    with open(input_path, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader, None)
        if header is not None:
            pass  # The specification guarantees the exact header.

        for row in reader:
            if is_blank_row(row):
                continue

            record = normalize_row(row)
            if record is None:
                skipped_invalid += 1
                continue

            row_id = record["id"]
            existing = records_by_id.get(row_id)
            if existing is None:
                records_by_id[row_id] = record
            elif record["score"] >= existing["score"]:
                dropped_duplicates += 1
                records_by_id[row_id] = record
            else:
                dropped_duplicates += 1

    ordered = [records_by_id[key] for key in sorted(records_by_id)]

    record_parts = []
    for record in ordered:
        record_parts.append(
            "    {"
            '"id": {}, "name": {}, "email": {}, "score": {}, "tags": {}'
            "}".format(
                json.dumps(record["id"], ensure_ascii=False),
                json.dumps(record["name"], ensure_ascii=False),
                json.dumps(record["email"], ensure_ascii=False),
                format_score(record["score"]),
                json.dumps(record["tags"], ensure_ascii=False),
            )
        )

    if record_parts:
        records_text = "[\n" + ",\n".join(record_parts) + "\n  ]"
    else:
        records_text = "[]"

    output_text = (
        "{\n"
        f'  "records": {records_text},\n'
        f'  "skipped_invalid": {skipped_invalid},\n'
        f'  "dropped_duplicates": {dropped_duplicates}\n'
        "}\n"
    )

    with open(output_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(output_text)

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
