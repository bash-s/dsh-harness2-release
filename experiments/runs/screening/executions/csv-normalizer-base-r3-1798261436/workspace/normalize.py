#!/usr/bin/env python3
"""Normalize a CSV file according to SPEC.md."""

import csv
import json
import re
import sys
from decimal import Decimal, ROUND_HALF_UP, localcontext

HEADER = ["id", "name", "email", "score", "tags"]

ID_RE = re.compile(r"^[A-Z]{2}-[0-9]{3}$")
SCORE_RE = re.compile(r"^[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)$")
WS_RE = re.compile(r"\s+")


def normalize_name(value):
    name = WS_RE.sub(" ", value.strip())
    if not name:
        return None
    return name


def normalize_email(value):
    email = value.strip().lower()
    if email.count("@") != 1:
        return None
    local, domain = email.split("@")
    if not local or not domain:
        return None
    if "." not in domain:
        return None
    if any(ch.isspace() for ch in domain):
        return None
    if "@" in domain:
        return None
    return email


def normalize_score(value):
    text = value.strip()
    if not SCORE_RE.fullmatch(text):
        return None
    try:
        number = Decimal(text)
    except Exception:
        return None
    if not number.is_finite():
        return None
    with localcontext() as ctx:
        ctx.prec = max(28, len(text) + 10)
        try:
            rounded = number.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        except Exception:
            return None
    return rounded


def normalize_tags(value):
    tags = []
    seen = set()
    for piece in value.split(";"):
        tag = piece.strip().lower()
        if not tag or tag in seen:
            continue
        seen.add(tag)
        tags.append(tag)
    tags.sort()
    return "|".join(tags)


def format_score(number):
    if number == 0:
        return "0"
    text = format(number, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def normalize_row(row):
    if len(row) != 5:
        return None
    raw_id, raw_name, raw_email, raw_score, raw_tags = row

    identifier = raw_id.strip()
    if not ID_RE.fullmatch(identifier):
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
        "id": identifier,
        "name": name,
        "email": email,
        "score": score,
        "tags": tags,
    }


def record_to_json(record):
    return (
        "{"
        '"id": ' + json.dumps(record["id"], ensure_ascii=False) + ", "
        '"name": ' + json.dumps(record["name"], ensure_ascii=False) + ", "
        '"email": ' + json.dumps(record["email"], ensure_ascii=False) + ", "
        '"score": ' + format_score(record["score"]) + ", "
        '"tags": ' + json.dumps(record["tags"], ensure_ascii=False)
        + "}"
    )


def main(argv):
    if len(argv) != 3:
        print("usage: python normalize.py <input_csv> <output_json>", file=sys.stderr)
        return 1

    input_path, output_path = argv[1], argv[2]

    with open(input_path, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, skipinitialspace=True)
        try:
            header = next(reader)
        except StopIteration:
            print("empty input file", file=sys.stderr)
            return 1

        if header != HEADER:
            print("invalid header", file=sys.stderr)
            return 1

        best_by_id = {}
        skipped_invalid = 0
        valid_count = 0

        for row in reader:
            # Ignore empty lines and whitespace-only lines.
            if not row:
                continue
            if len(row) == 1 and row[0].strip() == "":
                continue

            record = normalize_row(row)
            if record is None:
                skipped_invalid += 1
                continue

            valid_count += 1
            identifier = record["id"]
            current = best_by_id.get(identifier)
            if current is None:
                best_by_id[identifier] = record
            elif record["score"] >= current["score"]:
                # Greater score wins; on a tie the later row wins.
                best_by_id[identifier] = record
            # Otherwise the existing record wins; this row is dropped as duplicate.

    records = [best_by_id[key] for key in sorted(best_by_id)]
    dropped_duplicates = valid_count - len(records)

    record_lines = [record_to_json(record) for record in records]
    if record_lines:
        records_json = "[\n" + ",\n".join("    " + line for line in record_lines) + "\n  ]"
    else:
        records_json = "[]"

    output = (
        "{\n"
        '  "records": ' + records_json + ",\n"
        '  "skipped_invalid": ' + str(skipped_invalid) + ",\n"
        '  "dropped_duplicates": ' + str(dropped_duplicates) + "\n"
        "}\n"
    )

    with open(output_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(output)

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
