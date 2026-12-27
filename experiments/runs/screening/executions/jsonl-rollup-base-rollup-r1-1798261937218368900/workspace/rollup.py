#!/usr/bin/env python3
"""Roll up JSONL event records into a per-team JSON summary."""

import json
import math
import sys
from datetime import datetime, timezone
from decimal import Decimal
from fractions import Fraction
from uuid import uuid4

VALID_KINDS = ("bug", "feat", "chore")


def _reject_constant(value):
    raise ValueError("Invalid JSON constant: " + str(value))


def parse_instant(value):
    """Return an aware datetime for a valid ISO-8601 timestamp, else None."""
    if not isinstance(value, str):
        return None
    text = value
    if text.endswith("Z") or text.endswith("z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except (TypeError, ValueError):
        return None
    if dt.tzinfo is None or dt.utcoffset() is None:
        return None
    return dt


def validate_record(obj):
    if not isinstance(obj, dict):
        return None

    if "id" not in obj:
        return None
    raw_id = obj["id"]
    if not isinstance(raw_id, str):
        return None
    rec_id = raw_id.strip()
    if not rec_id:
        return None

    if "team" not in obj:
        return None
    raw_team = obj["team"]
    if not isinstance(raw_team, str):
        return None
    team = raw_team.strip().lower()
    if not team:
        return None

    if "kind" not in obj:
        return None
    raw_kind = obj["kind"]
    if not isinstance(raw_kind, str):
        return None
    kind = raw_kind.strip().lower()
    if kind not in VALID_KINDS:
        return None

    if "at" not in obj:
        return None
    instant = parse_instant(obj["at"])
    if instant is None:
        return None

    if "minutes" not in obj:
        return None
    raw_minutes = obj["minutes"]
    if isinstance(raw_minutes, bool):
        return None
    if isinstance(raw_minutes, int):
        if raw_minutes < 0:
            return None
        minutes = Fraction(raw_minutes)
    elif isinstance(raw_minutes, Decimal):
        if not raw_minutes.is_finite() or raw_minutes < 0:
            return None
        minutes = Fraction(raw_minutes)
    elif isinstance(raw_minutes, float):
        if not math.isfinite(raw_minutes) or raw_minutes < 0:
            return None
        minutes = Fraction(Decimal(repr(raw_minutes)))
    else:
        return None

    tags = set()
    if "tags" in obj:
        raw_tags = obj["tags"]
        if not isinstance(raw_tags, list):
            return None
        for item in raw_tags:
            if not isinstance(item, str):
                return None
            tag = item.strip().lower()
            if tag:
                tags.add(tag)

    return {
        "id": rec_id,
        "team": team,
        "kind": kind,
        "instant": instant,
        "minutes": minutes,
        "tags": tags,
    }


def round_half_up_cents(total):
    """Round a non-negative Fraction to hundredths using round-half-up."""
    numerator = total.numerator
    denominator = total.denominator
    return (200 * numerator + denominator) // (2 * denominator)


def format_cents(cents):
    return "{}.{:02d}".format(cents // 100, cents % 100)


def format_utc(dt):
    utc = dt.astimezone(timezone.utc)
    return "{:04d}-{:02d}-{:02d}T{:02d}:{:02d}:{:02d}Z".format(
        utc.year, utc.month, utc.day, utc.hour, utc.minute, utc.second
    )


def rollup(input_path, output_path):
    kept = {}
    invalid_lines = 0
    dropped_duplicates = 0

    with open(input_path, "r", encoding="utf-8-sig") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                obj = json.loads(
                    line,
                    parse_float=Decimal,
                    parse_constant=_reject_constant,
                )
            except Exception:
                invalid_lines += 1
                continue

            record = validate_record(obj)
            if record is None:
                invalid_lines += 1
                continue

            rec_id = record["id"]
            existing = kept.get(rec_id)
            if existing is None:
                kept[rec_id] = record
            else:
                dropped_duplicates += 1
                if record["instant"] <= existing["instant"]:
                    kept[rec_id] = record

    teams = {}
    for record in kept.values():
        team = record["team"]
        agg = teams.get(team)
        if agg is None:
            agg = {
                "events": 0,
                "minutes": Fraction(0),
                "kind_counts": {kind: 0 for kind in VALID_KINDS},
                "latest": record["instant"],
                "tags": set(),
            }
            teams[team] = agg
        agg["events"] += 1
        agg["minutes"] += record["minutes"]
        agg["kind_counts"][record["kind"]] += 1
        if record["instant"] > agg["latest"]:
            agg["latest"] = record["instant"]
        agg["tags"].update(record["tags"])

    token = "__ROLLUP_TOTAL_MINUTES_" + uuid4().hex + "_"
    placeholders = {}
    team_entries = []
    for index, team in enumerate(sorted(teams)):
        agg = teams[team]
        cents = round_half_up_cents(agg["minutes"])
        placeholder = "{}{}__".format(token, index)
        placeholders['"{}"'.format(placeholder)] = format_cents(cents)
        team_entries.append(
            {
                "team": team,
                "events": agg["events"],
                "total_minutes": placeholder,
                "kind_counts": {
                    "bug": agg["kind_counts"]["bug"],
                    "feat": agg["kind_counts"]["feat"],
                    "chore": agg["kind_counts"]["chore"],
                },
                "latest_at": format_utc(agg["latest"]),
                "tags": sorted(agg["tags"]),
            }
        )

    output = {
        "generated_by": "rollup-v1",
        "teams": team_entries,
        "invalid_lines": invalid_lines,
        "dropped_duplicates": dropped_duplicates,
    }

    text = json.dumps(output, ensure_ascii=False, indent=2)
    for quoted, raw in placeholders.items():
        text = text.replace(quoted, raw)

    with open(output_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
        handle.write("\n")


def main(argv):
    if len(argv) != 3:
        sys.stderr.write("Usage: python rollup.py <input_jsonl> <output_json>\n")
        return 2
    rollup(argv[1], argv[2])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
