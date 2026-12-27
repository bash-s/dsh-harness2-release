#!/usr/bin/env python3
"""Aggregate a JSONL event log into a per-team rollup JSON file."""

import json
import sys
from datetime import datetime, timezone
from decimal import Decimal
from fractions import Fraction


def _reject_constant(value):
    raise ValueError("non-finite JSON number: %s" % (value,))


def _parse_timestamp(value):
    if not isinstance(value, str):
        raise ValueError("timestamp must be a string")
    text = value
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    dt = datetime.fromisoformat(text)
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError("timestamp must include a UTC offset")
    return dt.astimezone(timezone.utc)


def _validate_record(obj):
    """Return a normalized record dict, or None when the line is invalid."""
    if not isinstance(obj, dict):
        return None

    if "id" not in obj:
        return None
    raw_id = obj["id"]
    if not isinstance(raw_id, str) or raw_id.strip() == "":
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
    if kind not in ("bug", "feat", "chore"):
        return None

    if "at" not in obj:
        return None
    try:
        at_utc = _parse_timestamp(obj["at"])
    except (ValueError, TypeError, OverflowError):
        return None

    if "minutes" not in obj:
        return None
    raw_minutes = obj["minutes"]
    if isinstance(raw_minutes, bool):
        return None
    if not isinstance(raw_minutes, (Decimal, int, float)):
        return None
    if isinstance(raw_minutes, float):
        # Only occurs if somehow parsed as float; reject non-finite values.
        if raw_minutes != raw_minutes or raw_minutes in (float("inf"), float("-inf")):
            return None
        raw_minutes = Decimal(str(raw_minutes))
    if not isinstance(raw_minutes, Decimal) or not raw_minutes.is_finite():
        return None
    if raw_minutes < 0:
        return None
    minutes = Fraction(raw_minutes)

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
        "id": raw_id,
        "team": team,
        "kind": kind,
        "at": at_utc,
        "minutes": minutes,
        "tags": tags,
    }


def _round_half_up_cents(total):
    """Round a non-negative Fraction to 2 decimal places, half up; return cents."""
    scaled = total * 100
    quotient, remainder = divmod(scaled.numerator, scaled.denominator)
    if remainder * 2 >= scaled.denominator:
        quotient += 1
    return quotient


def _format_cents(cents):
    if cents % 100 == 0:
        return str(cents // 100)
    whole = cents // 100
    frac = cents % 100
    text = "%d.%02d" % (whole, frac)
    return text.rstrip("0").rstrip(".")


def _format_utc(dt):
    return "%04d-%02d-%02dT%02d:%02d:%02dZ" % (
        dt.year,
        dt.month,
        dt.day,
        dt.hour,
        dt.minute,
        dt.second,
    )


class _RawNumber:
    def __init__(self, text):
        self.text = text


def _to_json(value):
    if isinstance(value, dict):
        items = []
        for key, item in value.items():
            items.append(json.dumps(key, ensure_ascii=False) + ":" + _to_json(item))
        return "{" + ",".join(items) + "}"
    if isinstance(value, list):
        return "[" + ",".join(_to_json(item) for item in value) + "]"
    if isinstance(value, _RawNumber):
        return value.text
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return "null"
    if isinstance(value, int):
        return str(value)
    raise TypeError("unsupported JSON value: %r" % (value,))


def rollup(input_path, output_path):
    invalid_lines = 0
    valid_count = 0
    kept_by_id = {}

    with open(input_path, "r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                obj = json.loads(
                    line,
                    parse_float=Decimal,
                    parse_int=Decimal,
                    parse_constant=_reject_constant,
                )
            except Exception:
                invalid_lines += 1
                continue

            record = _validate_record(obj)
            if record is None:
                invalid_lines += 1
                continue

            valid_count += 1
            rid = record["id"]
            existing = kept_by_id.get(rid)
            if existing is None:
                kept_by_id[rid] = record
            else:
                # Keep earliest instant; on ties keep the later occurrence.
                if record["at"] <= existing["at"]:
                    kept_by_id[rid] = record

    dropped_duplicates = valid_count - len(kept_by_id)

    team_data = {}
    for record in kept_by_id.values():
        team = record["team"]
        info = team_data.get(team)
        if info is None:
            info = {
                "events": 0,
                "total_minutes": Fraction(0),
                "kind_counts": {"bug": 0, "feat": 0, "chore": 0},
                "latest_at": record["at"],
                "tags": set(),
            }
            team_data[team] = info
        info["events"] += 1
        info["total_minutes"] += record["minutes"]
        info["kind_counts"][record["kind"]] += 1
        if record["at"] > info["latest_at"]:
            info["latest_at"] = record["at"]
        info["tags"].update(record["tags"])

    teams = []
    for team in sorted(team_data):
        info = team_data[team]
        cents = _round_half_up_cents(info["total_minutes"])
        teams.append(
            {
                "team": team,
                "events": info["events"],
                "total_minutes": _RawNumber(_format_cents(cents)),
                "kind_counts": {
                    "bug": info["kind_counts"]["bug"],
                    "feat": info["kind_counts"]["feat"],
                    "chore": info["kind_counts"]["chore"],
                },
                "latest_at": _format_utc(info["latest_at"]),
                "tags": sorted(info["tags"]),
            }
        )

    result = {
        "generated_by": "rollup-v1",
        "teams": teams,
        "invalid_lines": invalid_lines,
        "dropped_duplicates": dropped_duplicates,
    }

    with open(output_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(_to_json(result))
        handle.write("\n")


def main(argv):
    if len(argv) != 3:
        sys.stderr.write("usage: python rollup.py <input_jsonl> <output_json>\n")
        return 2
    rollup(argv[1], argv[2])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
