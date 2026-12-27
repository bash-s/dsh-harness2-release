#!/usr/bin/env python3
"""JSONL rollup CLI implementing SPEC.md."""

import json
import math
import sys
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP, getcontext

# Large precision so exact decimal sums and quantization never lose digits.
getcontext().prec = 10000

KINDS = ("bug", "feat", "chore")


def _reject_constant(token):
    raise ValueError("non-finite JSON constant: " + token)


def parse_at(value):
    if not isinstance(value, str):
        return None
    text = value
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None or dt.utcoffset() is None:
        return None
    return dt


def normalize_tags(value):
    if not isinstance(value, list):
        return None
    tags = []
    seen = set()
    for item in value:
        if not isinstance(item, str):
            return None
        tag = item.strip().lower()
        if not tag:
            continue
        if tag in seen:
            continue
        seen.add(tag)
        tags.append(tag)
    return tags


def validate_record(obj):
    if not isinstance(obj, dict):
        return None

    raw_id = obj.get("id")
    if not isinstance(raw_id, str):
        return None
    record_id = raw_id.strip()
    if not record_id:
        return None

    raw_team = obj.get("team")
    if not isinstance(raw_team, str):
        return None
    team = raw_team.strip().lower()
    if not team:
        return None

    raw_kind = obj.get("kind")
    if not isinstance(raw_kind, str):
        return None
    kind = raw_kind.strip().lower()
    if kind not in KINDS:
        return None

    at = parse_at(obj.get("at"))
    if at is None:
        return None

    if "minutes" not in obj:
        return None
    raw_minutes = obj.get("minutes")
    if isinstance(raw_minutes, bool):
        return None
    if isinstance(raw_minutes, int):
        minutes = Decimal(raw_minutes)
    elif isinstance(raw_minutes, Decimal):
        if not raw_minutes.is_finite():
            return None
        minutes = raw_minutes
    elif isinstance(raw_minutes, float):
        if not math.isfinite(raw_minutes):
            return None
        minutes = Decimal(str(raw_minutes))
    else:
        return None
    if not minutes.is_finite() or minutes < 0:
        return None

    if "tags" in obj:
        tags = normalize_tags(obj["tags"])
        if tags is None:
            return None
    else:
        tags = []

    return {
        "id": record_id,
        "team": team,
        "kind": kind,
        "at": at,
        "minutes": minutes,
        "tags": tags,
    }


def quantize_minutes(total):
    rounded = total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if rounded == 0:
        rounded = Decimal("0.00")
    return rounded


def encode_json(value):
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("non-finite output number")
        return repr(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        return "[" + ",".join(encode_json(item) for item in value) + "]"
    if isinstance(value, dict):
        parts = []
        for key, item in value.items():
            parts.append(json.dumps(str(key), ensure_ascii=False) + ":" + encode_json(item))
        return "{" + ",".join(parts) + "}"
    raise TypeError("unsupported output type: %r" % type(value))


def process(input_path):
    best = {}
    order = 0
    invalid_lines = 0
    dropped_duplicates = 0

    with open(input_path, "r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip() == "":
                continue
            try:
                obj = json.loads(
                    line,
                    parse_float=Decimal,
                    parse_constant=_reject_constant,
                )
            except (ValueError, TypeError):
                invalid_lines += 1
                continue

            record = validate_record(obj)
            if record is None:
                invalid_lines += 1
                continue

            order += 1
            record["order"] = order
            record_id = record["id"]
            current = best.get(record_id)
            if current is None:
                best[record_id] = record
            else:
                dropped_duplicates += 1
                if record["at"] <= current["at"]:
                    # Earliest instant wins; on equal instant keep later row.
                    best[record_id] = record

    teams = {}
    for record in best.values():
        team = record["team"]
        bucket = teams.get(team)
        if bucket is None:
            bucket = {
                "events": 0,
                "total": Decimal(0),
                "kind_counts": {"bug": 0, "feat": 0, "chore": 0},
                "latest_at": record["at"],
                "tags": set(),
            }
            teams[team] = bucket
        bucket["events"] += 1
        bucket["total"] += record["minutes"]
        bucket["kind_counts"][record["kind"]] += 1
        if record["at"] > bucket["latest_at"]:
            bucket["latest_at"] = record["at"]
        bucket["tags"].update(record["tags"])

    team_list = []
    for team in sorted(teams):
        bucket = teams[team]
        latest_utc = bucket["latest_at"].astimezone(timezone.utc)
        team_list.append(
            {
                "team": team,
                "events": bucket["events"],
                "total_minutes": quantize_minutes(bucket["total"]),
                "kind_counts": {
                    "bug": bucket["kind_counts"]["bug"],
                    "feat": bucket["kind_counts"]["feat"],
                    "chore": bucket["kind_counts"]["chore"],
                },
                "latest_at": latest_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "tags": sorted(bucket["tags"]),
            }
        )

    return {
        "generated_by": "rollup-v1",
        "teams": team_list,
        "invalid_lines": invalid_lines,
        "dropped_duplicates": dropped_duplicates,
    }


def main(argv):
    if len(argv) != 2:
        sys.stderr.write("usage: python rollup.py <input_jsonl> <output_json>\n")
        return 2
    input_path, output_path = argv
    result = process(input_path)
    text = encode_json(result)
    with open(output_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
        handle.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
