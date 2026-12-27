#!/usr/bin/env python3
"""CSV normalizer implementing SPEC.md."""

import csv
import json
import re
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext

HEADER = ["id", "name", "email", "score", "tags"]
ID_RE = re.compile(r"^[A-Z]{2}-[0-9]{3}$")
WS_RE = re.compile(r"\s+")


def normalize_score(raw):
    s = raw.strip()
    if not s:
        return None
    try:
        value = Decimal(s)
        if not value.is_finite():
            return None
        digits = len(value.as_tuple().digits)
        needed = max(100, digits + abs(value.adjusted()) + 20)
        with localcontext() as ctx:
            ctx.prec = needed
            return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError):
        return None


def normalize_row(row):
    if len(row) != 5:
        return None

    id_value = row[0].strip()
    if ID_RE.fullmatch(id_value) is None:
        return None

    name = WS_RE.sub(" ", row[1].strip())
    if not name:
        return None

    email = row[2].strip().lower()
    if email.count("@") != 1:
        return None
    local, domain = email.split("@")
    if not local or not domain:
        return None
    if "." not in domain:
        return None
    if any(ch.isspace() for ch in domain):
        return None

    score = normalize_score(row[3])
    if score is None:
        return None

    tags = []
    seen = set()
    for piece in row[4].split(";"):
        tag = piece.strip().lower()
        if not tag:
            continue
        if tag not in seen:
            seen.add(tag)
            tags.append(tag)
    tags.sort()
    tags_value = "|".join(tags)

    return {
        "id": id_value,
        "name": name,
        "email": email,
        "score": score,
        "tags": tags_value,
    }


def format_score(value):
    s = format(value, "f")
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    if s in ("", "-0", "+0"):
        s = "0"
    return s


def dump_json(records, skipped_invalid, dropped_duplicates):
    record_parts = []
    for rec in records:
        record_parts.append(
            '{"id": %s, "name": %s, "email": %s, "score": %s, "tags": %s}'
            % (
                json.dumps(rec["id"], ensure_ascii=False),
                json.dumps(rec["name"], ensure_ascii=False),
                json.dumps(rec["email"], ensure_ascii=False),
                format_score(rec["score"]),
                json.dumps(rec["tags"], ensure_ascii=False),
            )
        )
    if record_parts:
        records_text = "[\n    " + ",\n    ".join(record_parts) + "\n  ]"
    else:
        records_text = "[]"
    return (
        "{\n"
        '  "records": %s,\n'
        '  "skipped_invalid": %d,\n'
        '  "dropped_duplicates": %d\n'
        "}\n" % (records_text, skipped_invalid, dropped_duplicates)
    )


def main(argv):
    if len(argv) != 2:
        sys.stderr.write("usage: python normalize.py <input_csv> <output_json>\n")
        return 2
    input_path, output_path = argv

    with open(input_path, "r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.reader(handle))

    if not rows or rows[0] != HEADER:
        sys.stderr.write("input header must be exactly: id,name,email,score,tags\n")
        return 1

    skipped_invalid = 0
    dropped_duplicates = 0
    best = {}

    for row in rows[1:]:
        if len(row) == 0 or (len(row) == 1 and row[0].strip() == ""):
            continue
        record = normalize_row(row)
        if record is None:
            skipped_invalid += 1
            continue
        id_value = record["id"]
        existing = best.get(id_value)
        if existing is not None:
            dropped_duplicates += 1
            if record["score"] >= existing["score"]:
                best[id_value] = record
        else:
            best[id_value] = record

    records = [best[key] for key in sorted(best)]
    output = dump_json(records, skipped_invalid, dropped_duplicates)
    with open(output_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(output)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
