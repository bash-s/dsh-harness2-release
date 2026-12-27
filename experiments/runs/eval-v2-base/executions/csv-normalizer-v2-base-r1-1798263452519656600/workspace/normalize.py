#!/usr/bin/env python3
"""Normalize a UTF-8 CSV file into a JSON summary."""

import csv
import json
import re
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext

HEADER = ["id", "name", "email", "score", "tags"]

ID_RE = re.compile(r"^[A-Z]{2}-[0-9]{3}$")
SCORE_RE = re.compile(r"^[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)$")
WS_RE = re.compile(r"\s+")


def is_blank_row(row):
    """Return True for an empty line or a line containing only whitespace."""
    return all(cell.strip() == "" for cell in row)


def normalize_id(value):
    value = value.strip()
    if ID_RE.fullmatch(value) is None:
        return None
    return value


def normalize_name(value):
    value = WS_RE.sub(" ", value.strip())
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
    if "@" in domain or any(ch.isspace() for ch in domain):
        return None
    return value


def normalize_score(value):
    text = value.strip()
    if SCORE_RE.fullmatch(text) is None:
        return None
    try:
        number = Decimal(text)
    except InvalidOperation:
        return None
    if not number.is_finite():
        return None

    with localcontext() as ctx:
        ctx.prec = max(28, len(text) + 10)
        try:
            rounded = number.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        except InvalidOperation:
            return None
    return rounded


def normalize_tags(value):
    tags = {
        piece.strip().lower()
        for piece in value.split(";")
        if piece.strip()
    }
    return "|".join(sorted(tags))


def normalize_row(row):
    if len(row) != 5:
        return None

    record_id = normalize_id(row[0])
    if record_id is None:
        return None

    name = normalize_name(row[1])
    if name is None:
        return None

    email = normalize_email(row[2])
    if email is None:
        return None

    score = normalize_score(row[3])
    if score is None:
        return None

    tags = normalize_tags(row[4])

    return {
        "id": record_id,
        "name": name,
        "email": email,
        "score": score,
        "tags": tags,
    }


def format_score(value):
    """Render a Decimal rounded to 2dp as a JSON number literal."""
    if value == value.to_integral_value():
        return str(int(value))
    text = format(value, "f").rstrip("0").rstrip(".")
    return text


def write_output(path, records, skipped_invalid, dropped_duplicates):
    lines = ["{", '  "records": [']
    for index, record in enumerate(records):
        item = (
            '    {"id": '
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
        if index < len(records) - 1:
            item += ","
        lines.append(item)
    lines.append("  ],")
    lines.append('  "skipped_invalid": ' + str(skipped_invalid) + ",")
    lines.append('  "dropped_duplicates": ' + str(dropped_duplicates))
    lines.append("}")
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines) + "\n")


def main(argv):
    if len(argv) != 3:
        print("Usage: python normalize.py <input_csv> <output_json>", file=sys.stderr)
        return 2

    input_path, output_path = argv[1], argv[2]

    with open(input_path, "r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.reader(handle))

    index = 0
    while index < len(rows) and is_blank_row(rows[index]):
        index += 1

    if index >= len(rows):
        header = []
    else:
        header = [cell.strip() for cell in rows[index]]
        index += 1

    if header != HEADER:
        print("Invalid CSV header", file=sys.stderr)
        return 1

    winners = {}
    valid_count = 0
    skipped_invalid = 0

    for row in rows[index:]:
        if is_blank_row(row):
            continue

        record = normalize_row(row)
        if record is None:
            skipped_invalid += 1
            continue

        valid_count += 1
        record_id = record["id"]
        existing = winners.get(record_id)
        if existing is None or record["score"] >= existing["score"]:
            winners[record_id] = record

    records = sorted(winners.values(), key=lambda item: item["id"])
    dropped_duplicates = valid_count - len(records)

    write_output(output_path, records, skipped_invalid, dropped_duplicates)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
