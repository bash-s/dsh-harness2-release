#!/usr/bin/env python3
"""Normalize a CSV file according to SPEC.md and write a JSON report."""

import csv
import json
import re
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext

HEADER = ["id", "name", "email", "score", "tags"]

ID_RE = re.compile(r"^[A-Z]{2}-[0-9]{3}$")
SCORE_RE = re.compile(r"^[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)$")
WHITESPACE_RE = re.compile(r"\s+")

TWO_PLACES = Decimal("0.01")


def normalize_id(value):
    value = value.strip()
    if ID_RE.fullmatch(value):
        return value
    return None


def normalize_name(value):
    value = WHITESPACE_RE.sub(" ", value.strip())
    if not value:
        return None
    return value


def normalize_email(value):
    value = value.strip().lower()
    if value.count("@") != 1:
        return None
    local, domain = value.split("@")
    if not local or not domain:
        return None
    if "." not in domain:
        return None
    if any(ch.isspace() for ch in domain):
        return None
    return value


def normalize_score(value):
    value = value.strip()
    if not SCORE_RE.fullmatch(value):
        return None
    try:
        with localcontext() as ctx:
            ctx.prec = max(50, len(value) + 10)
            number = Decimal(value)
            if not number.is_finite():
                return None
            rounded = number.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError):
        return None
    if rounded == 0:
        rounded = Decimal("0.00")
    return rounded


def normalize_tags(value):
    tags = set()
    for piece in value.split(";"):
        piece = piece.strip().lower()
        if piece:
            tags.add(piece)
    return "|".join(sorted(tags))


def format_number(number):
    text = format(number, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    if text in ("", "-0"):
        text = "0"
    return text


def encode_record(record):
    return (
        '{"id":'
        + json.dumps(record["id"], ensure_ascii=False)
        + ',"name":'
        + json.dumps(record["name"], ensure_ascii=False)
        + ',"email":'
        + json.dumps(record["email"], ensure_ascii=False)
        + ',"score":'
        + format_number(record["score"])
        + ',"tags":'
        + json.dumps(record["tags"], ensure_ascii=False)
        + "}"
    )


def normalize(input_path):
    kept = {}
    skipped_invalid = 0
    dropped_duplicates = 0

    with open(input_path, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        header_seen = False
        for row in reader:
            # Skip blank lines (including whitespace-only rows).
            if not row or all(cell.strip() == "" for cell in row):
                continue
            if not header_seen:
                header_seen = True
                if [cell.strip() for cell in row] == HEADER:
                    continue
            if len(row) != 5:
                skipped_invalid += 1
                continue

            raw_id, raw_name, raw_email, raw_score, raw_tags = row
            record_id = normalize_id(raw_id)
            name = normalize_name(raw_name)
            email = normalize_email(raw_email)
            score = normalize_score(raw_score)

            if (
                record_id is None
                or name is None
                or email is None
                or score is None
            ):
                skipped_invalid += 1
                continue

            record = {
                "id": record_id,
                "name": name,
                "email": email,
                "score": score,
                "tags": normalize_tags(raw_tags),
            }

            previous = kept.get(record_id)
            if previous is None:
                kept[record_id] = record
            elif score >= previous["score"]:
                # Greater score wins; equal score keeps the later row.
                kept[record_id] = record
                dropped_duplicates += 1
            else:
                dropped_duplicates += 1

    records = [kept[key] for key in sorted(kept)]
    return records, skipped_invalid, dropped_duplicates


def write_output(output_path, records, skipped_invalid, dropped_duplicates):
    if records:
        record_lines = ",\n    ".join(encode_record(r) for r in records)
        records_json = "[\n    " + record_lines + "\n  ]"
    else:
        records_json = "[]"

    document = (
        "{\n"
        '  "records": ' + records_json + ",\n"
        '  "skipped_invalid": ' + str(skipped_invalid) + ",\n"
        '  "dropped_duplicates": ' + str(dropped_duplicates) + "\n"
        "}\n"
    )
    with open(output_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(document)


def main(argv):
    if len(argv) != 3:
        sys.stderr.write("Usage: python normalize.py <input_csv> <output_json>\n")
        return 2
    records, skipped_invalid, dropped_duplicates = normalize(argv[1])
    write_output(argv[2], records, skipped_invalid, dropped_duplicates)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
