#!/usr/bin/env python3
"""Normalize a CSV export of records according to SPEC.md."""

import csv
import json
import re
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext

ID_RE = re.compile(r"^[A-Z]{2}-[0-9]{3}$")
SCORE_RE = re.compile(
    r"^[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?$"
)
SPACE_RUN_RE = re.compile(r"[ \t]+")


def is_blank(row):
    return len(row) == 0 or (len(row) == 1 and row[0].strip() == "")


def normalize_name(value):
    value = value.strip()
    value = SPACE_RUN_RE.sub(" ", value)
    return value


def normalize_email(value):
    value = value.strip().lower()
    if value.count("@") != 1:
        return None
    local, domain = value.split("@", 1)
    if not local or not domain:
        return None
    if "." not in domain:
        return None
    if "@" in domain:
        return None
    if any(ch.isspace() for ch in domain):
        return None
    return value


def parse_and_round_score(value):
    value = value.strip()
    if not value or not SCORE_RE.fullmatch(value):
        return None
    try:
        number = Decimal(value)
    except (InvalidOperation, ValueError, OverflowError):
        return None
    try:
        if not number.is_finite():
            return None
        if number == 0:
            return Decimal("0.0")
        exponent = number.as_tuple().exponent
        if exponent >= -2:
            # Already exact to at most two decimal places.
            return number
        adjusted = number.adjusted()
        if adjusted <= -1000:
            # Far below half of a hundredth; rounds to zero.
            return Decimal("0.0")
        digits_len = len(number.as_tuple().digits)
        with localcontext() as ctx:
            ctx.prec = max(50, digits_len + abs(exponent) + 10)
            rounded = number.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ArithmeticError, ValueError, OverflowError):
        return None
    if rounded == 0:
        return Decimal("0.0")
    return rounded


def normalize_tags(value):
    pieces = []
    seen = set()
    for piece in value.split(";"):
        piece = piece.strip().lower()
        if piece and piece not in seen:
            seen.add(piece)
            pieces.append(piece)
    pieces.sort()
    return "|".join(pieces)


def normalize_row(row):
    if len(row) != 5:
        return None
    raw_id, raw_name, raw_email, raw_score, raw_tags = row
    identifier = raw_id.strip()
    if not ID_RE.fullmatch(identifier):
        return None
    name = normalize_name(raw_name)
    if not name:
        return None
    email = normalize_email(raw_email)
    if email is None:
        return None
    score = parse_and_round_score(raw_score)
    if score is None:
        return None
    tags = normalize_tags(raw_tags)
    return {
        "id": identifier,
        "name": name,
        "email": email,
        "score": score,
        "tags": tags,
    }


def decimal_json_number(value):
    text = str(value)
    if text.startswith("+"):
        text = text[1:]
    if text.startswith("."):
        text = "0" + text
    elif text.startswith("-."):
        text = "-0" + text[1:]
    return text


def serialize_output(records, skipped_invalid, dropped_duplicates):
    parts = []
    for record in records:
        score_text = decimal_json_number(record["score"])
        parts.append(
            "    {"
            + '"id": '
            + json.dumps(record["id"], ensure_ascii=False)
            + ', "name": '
            + json.dumps(record["name"], ensure_ascii=False)
            + ', "email": '
            + json.dumps(record["email"], ensure_ascii=False)
            + ', "score": '
            + score_text
            + ', "tags": '
            + json.dumps(record["tags"], ensure_ascii=False)
            + "}"
        )
    if parts:
        records_text = "[\n" + ",\n".join(parts) + "\n  ]"
    else:
        records_text = "[]"
    return (
        "{\n"
        '  "records": '
        + records_text
        + ",\n"
        + '  "skipped_invalid": '
        + str(skipped_invalid)
        + ",\n"
        + '  "dropped_duplicates": '
        + str(dropped_duplicates)
        + "\n}\n"
    )


def main(argv):
    if len(argv) != 3:
        sys.stderr.write("usage: python normalize.py <input_csv> <output_json>\n")
        return 2
    input_path, output_path = argv[1], argv[2]

    skipped_invalid = 0
    dropped_duplicates = 0
    by_id = {}

    try:
        with open(input_path, "r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.reader(handle)
            header_seen = False
            for row in reader:
                if is_blank(row):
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
                identifier = record["id"]
                existing = by_id.get(identifier)
                if existing is None:
                    by_id[identifier] = record
                else:
                    dropped_duplicates += 1
                    if record["score"] >= existing["score"]:
                        by_id[identifier] = record
    except csv.Error:
        # Treat a malformed CSV stream as containing no further usable rows.
        pass

    records = [by_id[key] for key in sorted(by_id)]
    output_text = serialize_output(records, skipped_invalid, dropped_duplicates)
    with open(output_path, "w", encoding="utf-8", newline="") as handle:
        handle.write(output_text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
