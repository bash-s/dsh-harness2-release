#!/usr/bin/env python3
"""Normalize a CSV file according to SPEC.md and write a JSON report."""

import csv
import json
import re
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext

ID_RE = re.compile(r"^[A-Z]{2}-[0-9]{3}$")
NAME_WS_RE = re.compile(r"[ \t]+")
NUMBER_RE = re.compile(r"^[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?$")
TWO_PLACES = Decimal("0.01")


def parse_score(raw):
    """Return the rounded Decimal score, or None if invalid."""
    text = raw.strip()
    if not NUMBER_RE.match(text):
        return None
    try:
        value = Decimal(text)
    except InvalidOperation:
        return None
    if not value.is_finite():
        return None
    digits = len(value.as_tuple().digits)
    if value == 0:
        adjusted = 0
    else:
        adjusted = value.adjusted()
    precision = max(60, digits + abs(adjusted) + 20)
    try:
        with localcontext() as ctx:
            ctx.prec = precision
            rounded = value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    except InvalidOperation:
        return None
    if not rounded.is_finite():
        return None
    if rounded == 0:
        rounded = Decimal("0.00")
    return rounded


def normalize_name(raw):
    name = NAME_WS_RE.sub(" ", raw.strip())
    if not name:
        return None
    return name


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
    tags = []
    seen = set()
    for piece in raw.split(";"):
        tag = piece.strip().lower()
        if not tag or tag in seen:
            continue
        seen.add(tag)
        tags.append(tag)
    tags.sort()
    return "|".join(tags)


def is_blank_row(row):
    return len(row) == 0 or (len(row) == 1 and row[0].strip() == "")


def normalize(input_path, output_path):
    records_by_id = {}
    skipped_invalid = 0
    dropped_duplicates = 0
    header_seen = False

    with open(input_path, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        for row in reader:
            if is_blank_row(row):
                continue
            if not header_seen:
                header_seen = True
                continue

            if len(row) != 5:
                skipped_invalid += 1
                continue

            raw_id, raw_name, raw_email, raw_score, raw_tags = row

            record_id = raw_id.strip()
            if not ID_RE.fullmatch(record_id):
                skipped_invalid += 1
                continue

            name = normalize_name(raw_name)
            if name is None:
                skipped_invalid += 1
                continue

            email = normalize_email(raw_email)
            if email is None:
                skipped_invalid += 1
                continue

            score = parse_score(raw_score)
            if score is None:
                skipped_invalid += 1
                continue

            tags = normalize_tags(raw_tags)

            record = {
                "id": record_id,
                "name": name,
                "email": email,
                "score": score,
                "tags": tags,
            }

            existing = records_by_id.get(record_id)
            if existing is None:
                records_by_id[record_id] = record
            else:
                dropped_duplicates += 1
                if score >= existing["score"]:
                    records_by_id[record_id] = record

    ordered = [records_by_id[key] for key in sorted(records_by_id)]

    record_strings = []
    for record in ordered:
        score_text = format(record["score"], "f")
        record_strings.append(
            '{"id": %s, "name": %s, "email": %s, "score": %s, "tags": %s}'
            % (
                json.dumps(record["id"], ensure_ascii=False),
                json.dumps(record["name"], ensure_ascii=False),
                json.dumps(record["email"], ensure_ascii=False),
                score_text,
                json.dumps(record["tags"], ensure_ascii=False),
            )
        )

    payload = (
        '{"records": [%s], "skipped_invalid": %d, "dropped_duplicates": %d}'
        % (", ".join(record_strings), skipped_invalid, dropped_duplicates)
    )

    with open(output_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(payload)
        handle.write("\n")


def main(argv):
    if len(argv) != 2:
        return 2
    normalize(argv[0], argv[1])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
