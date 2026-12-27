#!/usr/bin/env python3
"""Normalize a CSV file according to SPEC.md."""

import csv
import json
import re
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext

ID_RE = re.compile(r"[A-Z]{2}-[0-9]{3}")
SCORE_QUANTUM = Decimal("0.01")
HEADER = ["id", "name", "email", "score", "tags"]


def normalize_id(raw):
    value = raw.strip()
    if ID_RE.fullmatch(value) is None:
        return None
    return value


def normalize_name(raw):
    value = re.sub(r"[ \t]+", " ", raw.strip())
    if not value:
        return None
    return value


def normalize_email(raw):
    value = raw.strip().lower()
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


def normalize_score(raw):
    text = raw.strip()
    if not text:
        return None
    if "_" in text:
        return None
    try:
        number = Decimal(text)
    except (InvalidOperation, ValueError):
        return None
    if not number.is_finite():
        return None
    try:
        with localcontext() as ctx:
            ctx.prec = max(60, len(text) + 20, number.adjusted() + 20)
            rounded = number.quantize(SCORE_QUANTUM, rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError):
        return None
    if rounded.is_zero():
        rounded = Decimal("0.00")
    return rounded


def normalize_tags(raw):
    tags = set()
    for piece in raw.split(";"):
        tag = piece.strip().lower()
        if tag:
            tags.add(tag)
    return "|".join(sorted(tags))


def normalize_row(fields):
    if len(fields) != len(HEADER):
        return None
    raw_id, raw_name, raw_email, raw_score, raw_tags = fields

    row_id = normalize_id(raw_id)
    if row_id is None:
        return None
    name = normalize_name(raw_name)
    if name is None:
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


def read_data_rows(path):
    with open(path, "r", encoding="utf-8-sig", newline="") as handle:
        text = handle.read()
    lines = [line for line in text.splitlines() if line.strip() != ""]
    rows = list(csv.reader(lines))
    if not rows:
        return []
    return rows[1:]


def format_score(value):
    return format(value, "f")


def build_output(records, skipped_invalid, dropped_duplicates):
    record_texts = []
    for record in records:
        record_texts.append(
            "{"
            + '"id": '
            + json.dumps(record["id"], ensure_ascii=False)
            + ', "name": '
            + json.dumps(record["name"], ensure_ascii=False)
            + ', "email": '
            + json.dumps(record["email"], ensure_ascii=False)
            + ', "score": '
            + format_score(record["score"])
            + ', "tags": '
            + json.dumps(record["tags"], ensure_ascii=False)
            + "}"
        )
    return (
        '{"records": ['
        + ", ".join(record_texts)
        + '], "skipped_invalid": '
        + str(skipped_invalid)
        + ', "dropped_duplicates": '
        + str(dropped_duplicates)
        + "}\n"
    )


def main(argv):
    if len(argv) != 2:
        sys.stderr.write("usage: python normalize.py <input_csv> <output_json>\n")
        return 2
    input_csv, output_json = argv

    data_rows = read_data_rows(input_csv)

    skipped_invalid = 0
    dropped_duplicates = 0
    winners = {}

    for fields in data_rows:
        row = normalize_row(fields)
        if row is None:
            skipped_invalid += 1
            continue
        row_id = row["id"]
        existing = winners.get(row_id)
        if existing is None:
            winners[row_id] = row
        else:
            dropped_duplicates += 1
            if row["score"] >= existing["score"]:
                winners[row_id] = row

    records = [winners[key] for key in sorted(winners)]
    output_text = build_output(records, skipped_invalid, dropped_duplicates)
    with open(output_json, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(output_text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
