#!/usr/bin/env python3
"""Normalize a CSV file according to SPEC.md and write a JSON report."""

import csv
import json
import re
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext

ID_RE = re.compile(r"[A-Z]{2}-[0-9]{3}")
SCORE_RE = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")
WHITESPACE_RE = re.compile(r"\s+")


def normalize_row(row):
    """Return a normalized record dict, or None if the row is invalid."""
    if len(row) != 5:
        return None

    id_raw, name_raw, email_raw, score_raw, tags_raw = row

    # 1. id
    id_value = id_raw.strip()
    if ID_RE.fullmatch(id_value) is None:
        return None

    # 2. name
    name = WHITESPACE_RE.sub(" ", name_raw.strip())
    if not name:
        return None

    # 3. email
    email = email_raw.strip().lower()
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
    score_text = score_raw.strip()
    if SCORE_RE.fullmatch(score_text) is None:
        return None
    try:
        with localcontext() as ctx:
            ctx.prec = max(60, len(score_text) + 10)
            value = Decimal(score_text)
            if not value.is_finite():
                return None
            score = value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError):
        return None
    if score == 0:
        score = Decimal("0.00")

    # 5. tags
    tags = []
    seen = set()
    for piece in tags_raw.split(";"):
        tag = piece.strip().lower()
        if tag and tag not in seen:
            seen.add(tag)
            tags.append(tag)
    tags.sort()

    return {
        "id": id_value,
        "name": name,
        "email": email,
        "score": score,
        "tags": "|".join(tags),
    }


def main():
    if len(sys.argv) != 3:
        sys.stderr.write("usage: python normalize.py <input_csv> <output_json>\n")
        return 2

    input_path, output_path = sys.argv[1], sys.argv[2]

    records_by_id = {}
    skipped_invalid = 0
    dropped_duplicates = 0

    with open(input_path, "r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.reader(fh)
        next(reader, None)  # header
        for row in reader:
            # Skip truly blank lines and lines containing only whitespace.
            if len(row) == 0 or (len(row) == 1 and row[0].strip() == ""):
                continue

            record = normalize_row(row)
            if record is None:
                skipped_invalid += 1
                continue

            rid = record["id"]
            existing = records_by_id.get(rid)
            if existing is None:
                records_by_id[rid] = record
            else:
                dropped_duplicates += 1
                if record["score"] >= existing["score"]:
                    records_by_id[rid] = record

    records = sorted(records_by_id.values(), key=lambda r: r["id"])

    record_lines = []
    for record in records:
        record_lines.append(
            '    {"id": %s, "name": %s, "email": %s, "score": %s, "tags": %s}'
            % (
                json.dumps(record["id"], ensure_ascii=False),
                json.dumps(record["name"], ensure_ascii=False),
                json.dumps(record["email"], ensure_ascii=False),
                format(record["score"], "f"),
                json.dumps(record["tags"], ensure_ascii=False),
            )
        )

    lines = ["{", '  "records": [']
    if record_lines:
        lines.append(",\n".join(record_lines))
    lines.append("  ],")
    lines.append('  "skipped_invalid": %d,' % skipped_invalid)
    lines.append('  "dropped_duplicates": %d' % dropped_duplicates)
    lines.append("}")

    with open(output_path, "w", encoding="utf-8", newline="") as fh:
        fh.write("\n".join(lines) + "\n")

    return 0


if __name__ == "__main__":
    sys.exit(main())
