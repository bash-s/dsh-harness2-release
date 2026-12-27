#!/usr/bin/env python3
"""Normalize a CSV file according to SPEC.md."""

import csv
import json
import re
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


ID_RE = re.compile(r"^[A-Z]{2}-[0-9]{3}$")
TWO_PLACES = Decimal("0.01")


def normalize_row(row):
    """Return a normalized record dict, or None if the row is invalid."""
    if len(row) != 5:
        return None

    raw_id, raw_name, raw_email, raw_score, raw_tags = row

    # 1. id
    record_id = raw_id.strip()
    if not ID_RE.fullmatch(record_id):
        return None

    # 2. name
    name = re.sub(r"\s+", " ", raw_name.strip())
    if not name:
        return None

    # 3. email
    email = raw_email.strip().lower()
    if email.count("@") != 1:
        return None
    local, domain = email.split("@")
    if not local or not domain:
        return None
    if "." not in domain:
        return None
    if any(ch.isspace() for ch in domain):
        return None

    # 4. score
    score_text = raw_score.strip()
    try:
        score = Decimal(score_text)
    except InvalidOperation:
        return None
    if not score.is_finite():
        return None
    try:
        score = score.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    except InvalidOperation:
        return None
    if score == 0:
        score = Decimal("0.00")

    # 5. tags
    seen = set()
    tags = []
    for piece in raw_tags.split(";"):
        tag = piece.strip().lower()
        if tag and tag not in seen:
            seen.add(tag)
            tags.append(tag)
    tags.sort()
    tags_str = "|".join(tags)

    return {
        "id": record_id,
        "name": name,
        "email": email,
        "score": score,
        "tags": tags_str,
    }


def main(argv):
    if len(argv) != 3:
        sys.stderr.write("usage: python normalize.py <input_csv> <output_json>\n")
        return 2

    input_csv, output_json = argv[1], argv[2]

    records_by_id = {}
    skipped_invalid = 0
    dropped_duplicates = 0

    with open(input_csv, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        if header is None:
            header = []
        else:
            header = [h.strip() for h in header]

        for row in reader:
            # Skip blank lines (empty lines or whitespace-only lines).
            if not row or (len(row) == 1 and row[0].strip() == ""):
                continue

            record = normalize_row(row)
            if record is None:
                skipped_invalid += 1
                continue

            rid = record["id"]
            if rid in records_by_id:
                dropped_duplicates += 1
                if record["score"] >= records_by_id[rid]["score"]:
                    records_by_id[rid] = record
            else:
                records_by_id[rid] = record

    records = []
    for record in sorted(records_by_id.values(), key=lambda r: r["id"]):
        records.append({
            "id": record["id"],
            "name": record["name"],
            "email": record["email"],
            "score": float(record["score"]),
            "tags": record["tags"],
        })

    output = {
        "records": records,
        "skipped_invalid": skipped_invalid,
        "dropped_duplicates": dropped_duplicates,
    }

    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
        f.write("\n")

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
