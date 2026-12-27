#!/usr/bin/env python3
"""Normalize a CSV file according to SPEC.md."""

import csv
import json
import re
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext

ID_RE = re.compile(r"[A-Z]{2}-[0-9]{3}")
SCORE_RE = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")
TWO_PLACES = Decimal("0.01")


def parse_score(raw):
    """Return the rounded Decimal score, or None if invalid."""
    s = raw.strip()
    if not SCORE_RE.fullmatch(s):
        return None
    try:
        with localcontext() as ctx:
            ctx.prec = max(60, len(s) + 20)
            value = Decimal(s)
            if not value.is_finite():
                return None
            rounded = value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
            if rounded == 0:
                rounded = Decimal("0.00")
            return rounded
    except (InvalidOperation, ValueError):
        return None


def parse_email(raw):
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
    pieces = []
    seen = set()
    for piece in raw.split(";"):
        tag = piece.strip().lower()
        if tag and tag not in seen:
            seen.add(tag)
            pieces.append(tag)
    pieces.sort()
    return "|".join(pieces)


def normalize_name(raw):
    name = re.sub(r"[ \t]+", " ", raw.strip())
    return name if name else None


def main(argv):
    if len(argv) != 3:
        return 1
    input_path, output_path = argv[1], argv[2]

    with open(input_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        rows = list(reader)

    records_by_id = {}
    skipped_invalid = 0
    dropped_duplicates = 0

    for row in rows[1:]:
        if not row:
            continue
        if len(row) == 1 and row[0].strip() == "":
            continue
        if len(row) != 5:
            skipped_invalid += 1
            continue

        raw_id, raw_name, raw_email, raw_score, raw_tags = row

        rid = raw_id.strip()
        if not ID_RE.fullmatch(rid):
            skipped_invalid += 1
            continue

        name = normalize_name(raw_name)
        if name is None:
            skipped_invalid += 1
            continue

        email = parse_email(raw_email)
        if email is None:
            skipped_invalid += 1
            continue

        score = parse_score(raw_score)
        if score is None:
            skipped_invalid += 1
            continue

        tags = normalize_tags(raw_tags)
        record = {
            "id": rid,
            "name": name,
            "email": email,
            "score": score,
            "tags": tags,
        }

        existing = records_by_id.get(rid)
        if existing is None:
            records_by_id[rid] = record
        elif score >= existing["score"]:
            dropped_duplicates += 1
            records_by_id[rid] = record
        else:
            dropped_duplicates += 1

    records = []
    for rid in sorted(records_by_id):
        rec = records_by_id[rid]
        score_value = float(rec["score"])
        if score_value == 0:
            score_value = 0.0
        records.append(
            {
                "id": rec["id"],
                "name": rec["name"],
                "email": rec["email"],
                "score": score_value,
                "tags": rec["tags"],
            }
        )

    result = {
        "records": records,
        "skipped_invalid": skipped_invalid,
        "dropped_duplicates": dropped_duplicates,
    }

    with open(output_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write("\n")

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
