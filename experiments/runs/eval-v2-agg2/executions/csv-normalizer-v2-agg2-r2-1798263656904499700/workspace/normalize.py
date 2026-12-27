#!/usr/bin/env python3
"""Normalize a CSV file according to SPEC.md and write a JSON report."""

import csv
import json
import re
import sys
from decimal import Decimal, ROUND_HALF_UP, localcontext

ID_RE = re.compile(r"^[A-Z]{2}-[0-9]{3}$")
SCORE_RE = re.compile(r"^[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?$")
NAME_WS_RE = re.compile(r"[ \t]+")

csv.field_size_limit(min(sys.maxsize, 2 ** 31 - 1))


def is_blank_record(row):
    if len(row) == 0:
        return True
    if len(row) == 1 and row[0].strip() == "":
        return True
    return False


def parse_score(raw):
    text = raw.strip()
    if not text:
        return None
    if not SCORE_RE.fullmatch(text):
        return None
    try:
        with localcontext() as ctx:
            d = Decimal(text)
            if not d.is_finite():
                return None
            adjusted = d.adjusted() if d != 0 else 0
            ctx.prec = max(28, len(text) + 10, abs(adjusted) + 10)
            rounded = d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if rounded == 0:
                return Decimal("0")
            return rounded
    except Exception:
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
        piece = piece.strip().lower()
        if piece:
            tags.add(piece)
    return "|".join(sorted(tags))


def parse_row(row):
    """Return a normalized record dict, or None for an invalid row."""
    try:
        if len(row) != 5:
            return None
        raw_id, raw_name, raw_email, raw_score, raw_tags = row

        row_id = raw_id.strip()
        if not ID_RE.fullmatch(row_id):
            return None

        name = NAME_WS_RE.sub(" ", raw_name.strip())
        if not name:
            return None

        email = normalize_email(raw_email)
        if email is None:
            return None

        score = parse_score(raw_score)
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
    except Exception:
        return None


def serialize_record(record):
    score = record["score"]
    if score == 0:
        score_literal = "0.0"
    else:
        score_literal = format(score, "f")
    return (
        '{"id": %s, "name": %s, "email": %s, "score": %s, "tags": %s}'
        % (
            json.dumps(record["id"], ensure_ascii=False),
            json.dumps(record["name"], ensure_ascii=False),
            json.dumps(record["email"], ensure_ascii=False),
            score_literal,
            json.dumps(record["tags"], ensure_ascii=False),
        )
    )


def normalize(input_path, output_path):
    skipped_invalid = 0
    dropped_duplicates = 0
    winners = {}

    with open(input_path, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        header_seen = False
        for row in reader:
            if is_blank_record(row):
                continue
            if not header_seen:
                header_seen = True
                continue
            record = parse_row(row)
            if record is None:
                skipped_invalid += 1
                continue
            existing = winners.get(record["id"])
            if existing is None:
                winners[record["id"]] = record
            else:
                if record["score"] >= existing["score"]:
                    winners[record["id"]] = record
                    dropped_duplicates += 1
                else:
                    dropped_duplicates += 1

    records = [winners[key] for key in sorted(winners.keys())]
    return {
        "records": records,
        "skipped_invalid": skipped_invalid,
        "dropped_duplicates": dropped_duplicates,
    }


def write_output(output_path, result):
    record_texts = [serialize_record(record) for record in result["records"]]
    text = (
        "{\n"
        '  "records": [%s],\n'
        '  "skipped_invalid": %d,\n'
        '  "dropped_duplicates": %d\n'
        "}\n"
        % (
            ", ".join(record_texts),
            result["skipped_invalid"],
            result["dropped_duplicates"],
        )
    )
    with open(output_path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def main(argv):
    if len(argv) != 2:
        sys.stderr.write("usage: python normalize.py <input_csv> <output_json>\n")
        return 2
    input_path, output_path = argv
    result = normalize(input_path, output_path)
    write_output(output_path, result)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
