#!/usr/bin/env python3
"""JSONL rollup CLI.

Usage: python rollup.py <input_jsonl> <output_json>
"""

import json
import sys
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext

VALID_KINDS = ("bug", "feat", "chore")


def parse_instant(text):
    """Parse an ISO-8601 timestamp string with an explicit offset or Z.

    Returns an aware datetime, or None if the text is not acceptable.
    """
    if not isinstance(text, str):
        return None
    if text.endswith("Z"):
        candidate = text[:-1] + "+00:00"
    elif text.endswith("z"):
        return None
    else:
        candidate = text
    try:
        dt = datetime.fromisoformat(candidate)
    except ValueError:
        return None
    if dt.tzinfo is None or dt.utcoffset() is None:
        return None
    return dt


def reject_constant(_name):
    raise ValueError("non-standard JSON constant")


def parse_line(text):
    """Parse a JSON object line; return dict or None if invalid JSON/not object."""
    try:
        obj = json.loads(
            text,
            parse_float=Decimal,
            parse_int=Decimal,
            parse_constant=reject_constant,
        )
    except (ValueError, TypeError):
        return None
    if not isinstance(obj, dict):
        return None
    return obj


def validate_record(obj):
    """Validate and normalize a parsed JSON object.

    Returns a record dict or None if invalid.
    """
    # id
    raw_id = obj.get("id")
    if not isinstance(raw_id, str):
        return None
    record_id = raw_id.strip()
    if not record_id:
        return None

    # team
    raw_team = obj.get("team")
    if not isinstance(raw_team, str):
        return None
    team = raw_team.strip().lower()
    if not team:
        return None

    # kind
    raw_kind = obj.get("kind")
    if not isinstance(raw_kind, str):
        return None
    kind = raw_kind.strip().lower()
    if kind not in VALID_KINDS:
        return None

    # at
    instant = parse_instant(obj.get("at"))
    if instant is None:
        return None

    # minutes
    minutes = obj.get("minutes")
    if isinstance(minutes, bool) or not isinstance(minutes, (int, float, Decimal)):
        return None
    if not isinstance(minutes, Decimal):
        try:
            minutes = Decimal(str(minutes))
        except (InvalidOperation, ValueError):
            return None
    if not minutes.is_finite() or minutes < 0:
        return None

    # tags (optional)
    tags = []
    if "tags" in obj:
        raw_tags = obj["tags"]
        if not isinstance(raw_tags, list):
            return None
        seen = set()
        for item in raw_tags:
            if not isinstance(item, str):
                return None
            tag = item.strip().lower()
            if tag and tag not in seen:
                seen.add(tag)
                tags.append(tag)

    return {
        "id": record_id,
        "team": team,
        "kind": kind,
        "instant": instant,
        "minutes": minutes,
        "tags": tags,
    }


def round_total_minutes(minutes_list):
    if not minutes_list:
        return Decimal("0.00")
    max_int = 0
    max_frac = 0
    for value in minutes_list:
        tup = value.as_tuple()
        n = len(tup.digits)
        exp = tup.exponent
        if exp >= 0:
            int_digits = n + exp
            frac = 0
        else:
            frac = -exp
            int_digits = max(0, n - frac)
        if int_digits > max_int:
            max_int = int_digits
        if frac > max_frac:
            max_frac = frac
    precision = max(60, max_int + max_frac + 20)
    with localcontext() as ctx:
        ctx.prec = precision
        total = Decimal(0)
        for value in minutes_list:
            total += value
        return total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def format_utc(instant):
    utc = instant.astimezone(timezone.utc)
    return "%04d-%02d-%02dT%02d:%02d:%02dZ" % (
        utc.year,
        utc.month,
        utc.day,
        utc.hour,
        utc.minute,
        utc.second,
    )


def encode_json(value):
    """Serialize the result to JSON, emitting Decimals as bare JSON numbers."""
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        return "[" + ",".join(encode_json(item) for item in value) + "]"
    if isinstance(value, dict):
        parts = []
        for key, item in value.items():
            parts.append(json.dumps(str(key), ensure_ascii=False) + ":" + encode_json(item))
        return "{" + ",".join(parts) + "}"
    if value is None:
        return "null"
    raise TypeError("unsupported JSON value: %r" % (value,))


def main(argv):
    if len(argv) != 2:
        sys.stderr.write("usage: python rollup.py <input_jsonl> <output_json>\n")
        return 2
    input_path, output_path = argv

    invalid_lines = 0
    valid_records = []

    with open(input_path, "r", encoding="utf-8") as handle:
        for raw_line in handle:
            if not raw_line.strip():
                continue
            obj = parse_line(raw_line)
            if obj is None:
                invalid_lines += 1
                continue
            record = validate_record(obj)
            if record is None:
                invalid_lines += 1
                continue
            valid_records.append(record)

    # Resolve duplicate ids among valid records only.
    kept = {}
    dropped_duplicates = 0
    for record in valid_records:
        record_id = record["id"]
        existing = kept.get(record_id)
        if existing is None:
            kept[record_id] = record
        else:
            dropped_duplicates += 1
            if record["instant"] <= existing["instant"]:
                kept[record_id] = record

    # Aggregate by team.
    team_records = {}
    for record in kept.values():
        team_records.setdefault(record["team"], []).append(record)

    teams_output = []
    for team in sorted(team_records):
        records = team_records[team]
        kind_counts = {kind: 0 for kind in VALID_KINDS}
        tag_set = set()
        latest = None
        minutes_list = []
        for record in records:
            kind_counts[record["kind"]] += 1
            tag_set.update(record["tags"])
            minutes_list.append(record["minutes"])
            if latest is None or record["instant"] > latest:
                latest = record["instant"]
        teams_output.append(
            {
                "team": team,
                "events": len(records),
                "total_minutes": round_total_minutes(minutes_list),
                "kind_counts": kind_counts,
                "latest_at": format_utc(latest),
                "tags": sorted(tag_set),
            }
        )

    result = {
        "generated_by": "rollup-v1",
        "teams": teams_output,
        "invalid_lines": invalid_lines,
        "dropped_duplicates": dropped_duplicates,
    }

    text = encode_json(result) + "\n"
    with open(output_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
