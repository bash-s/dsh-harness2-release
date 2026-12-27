#!/usr/bin/env python3
"""Normalize a CSV file according to SPEC.md."""

import csv
import json
import re
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext

HEADER = ["id", "name", "email", "score", "tags"]
ID_RE = re.compile(r"[A-Z]{2}-[0-9]{3}")
DECIMAL_RE = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
WHITESPACE_RE = re.compile(r"\s+")
CENT = Decimal("0.01")


def parse_score(raw):
    text = raw.strip()
    if not DECIMAL_RE.fullmatch(text):
        return None
    try:
        value = Decimal(text)
    except (InvalidOperation, ValueError):
        return None
    if not value.is_finite():
        return None
    digits = len(text) + abs(value.adjusted()) + 20
    with localcontext() as ctx:
        ctx.prec = max(60, digits)
        rounded = value.quantize(CENT, rounding=ROUND_HALF_UP)
    if rounded == 0:
        rounded = Decimal("0.00")
    return rounded


def normalize_row(row):
    if len(row) != 5:
        return None
    raw_id, raw_name, raw_email, raw_score, raw_tags = row

    record_id = raw_id.strip()
    if not ID_RE.fullmatch(record_id):
        return None

    name = WHITESPACE_RE.sub(" ", raw_name.strip())
    if not name:
        return None

    email = raw_email.strip().lower()
    if email.count("@") != 1:
        return None
    local, domain = email.split("@")
    if not local or not domain:
        return None
    if "." not in domain or any(ch.isspace() for ch in domain):
        return None

    score = parse_score(raw_score)
    if score is None:
        return None

    tags = sorted({piece.strip().lower() for piece in raw_tags.split(";") if piece.strip()})

    return {
        "id": record_id,
        "name": name,
        "email": email,
        "score": score,
        "tags": "|".join(tags),
    }


def is_blank_row(row):
    if not row:
        return True
    return len(row) == 1 and row[0].strip() == ""


def read_records(input_path):
    records_by_id = {}
    skipped_invalid = 0
    dropped_duplicates = 0

    with open(input_path, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        try:
            header = next(reader)
        except StopIteration:
            raise ValueError("missing CSV header")
        if header != HEADER:
            raise ValueError("unexpected CSV header")

        for row in reader:
            if is_blank_row(row):
                continue
            record = normalize_row(row)
            if record is None:
                skipped_invalid += 1
                continue

            record_id = record["id"]
            previous = records_by_id.get(record_id)
            if previous is None:
                records_by_id[record_id] = record
            else:
                dropped_duplicates += 1
                if record["score"] >= previous["score"]:
                    records_by_id[record_id] = record

    records = [records_by_id[key] for key in sorted(records_by_id)]
    return records, skipped_invalid, dropped_duplicates


def format_score(value):
    return format(value, "f")


def write_output(output_path, records, skipped_invalid, dropped_duplicates):
    record_parts = []
    for record in records:
        record_parts.append(
            "{"
            + '"id": ' + json.dumps(record["id"], ensure_ascii=False)
            + ', "name": ' + json.dumps(record["name"], ensure_ascii=False)
            + ', "email": ' + json.dumps(record["email"], ensure_ascii=False)
            + ', "score": ' + format_score(record["score"])
            + ', "tags": ' + json.dumps(record["tags"], ensure_ascii=False)
            + "}"
        )

    if record_parts:
        records_text = "[\n    " + ",\n    ".join(record_parts) + "\n  ]"
    else:
        records_text = "[]"

    output_text = (
        "{\n"
        '  "records": ' + records_text + ",\n"
        '  "skipped_invalid": ' + str(skipped_invalid) + ",\n"
        '  "dropped_duplicates": ' + str(dropped_duplicates) + "\n"
        "}\n"
    )
    with open(output_path, "w", encoding="utf-8", newline="") as handle:
        handle.write(output_text)


def main(argv):
    if len(argv) != 3:
        sys.stderr.write("usage: python normalize.py <input_csv> <output_json>\n")
        return 2
    records, skipped_invalid, dropped_duplicates = read_records(argv[1])
    write_output(argv[2], records, skipped_invalid, dropped_duplicates)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
