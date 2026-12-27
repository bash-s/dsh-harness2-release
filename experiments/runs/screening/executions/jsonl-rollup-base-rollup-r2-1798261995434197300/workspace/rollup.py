#!/usr/bin/env python3
"""Aggregate event records from a JSONL file into a per-team rollup JSON file.

Usage:
    python rollup.py <input_jsonl> <output_json>
"""

import json
import sys
from datetime import datetime, timezone
from decimal import Decimal
from fractions import Fraction

VALID_KINDS = ("bug", "feat", "chore")


def _reject_constant(value):
    """Reject non-standard JSON constants such as NaN/Infinity."""
    raise ValueError("invalid JSON constant: %r" % (value,))


def _loads(line):
    return json.loads(
        line,
        parse_float=Decimal,
        parse_constant=_reject_constant,
    )


def _parse_at(value):
    """Parse an ISO-8601 timestamp with explicit UTC offset or Z.

    Returns a timezone-aware UTC datetime, or None if invalid.
    """
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    if text.endswith("Z") or text.endswith("z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except (ValueError, TypeError):
        return None
    if dt.tzinfo is None or dt.utcoffset() is None:
        return None
    try:
        return dt.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        return None


def _validate(obj):
    """Validate a parsed JSON value; return a normalized record or None."""
    if not isinstance(obj, dict):
        return None

    # id: string; trimmed must be non-empty.
    if "id" not in obj or not isinstance(obj["id"], str):
        return None
    record_id = obj["id"].strip()
    if not record_id:
        return None

    # team: string; trimmed and lowercased must be non-empty.
    if "team" not in obj or not isinstance(obj["team"], str):
        return None
    team = obj["team"].strip().lower()
    if not team:
        return None

    # kind: string; trimmed and lowercased must be bug/feat/chore.
    if "kind" not in obj or not isinstance(obj["kind"], str):
        return None
    kind = obj["kind"].strip().lower()
    if kind not in VALID_KINDS:
        return None

    # at: string with an ISO-8601 timestamp and explicit offset or Z.
    if "at" not in obj or not isinstance(obj["at"], str):
        return None
    at = _parse_at(obj["at"])
    if at is None:
        return None

    # minutes: JSON number (not bool/string), finite and >= 0.
    if "minutes" not in obj:
        return None
    minutes_raw = obj["minutes"]
    if isinstance(minutes_raw, bool):
        return None
    if isinstance(minutes_raw, (int, Decimal)):
        if isinstance(minutes_raw, Decimal):
            if not minutes_raw.is_finite():
                return None
            if minutes_raw < 0:
                return None
        else:
            if minutes_raw < 0:
                return None
        minutes = Fraction(minutes_raw)
    else:
        return None

    # tags: optional; if present must be an array of strings.
    tags = set()
    if "tags" in obj:
        tags_raw = obj["tags"]
        if not isinstance(tags_raw, list):
            return None
        for tag in tags_raw:
            if not isinstance(tag, str):
                return None
            normalized = tag.strip().lower()
            if normalized:
                tags.add(normalized)

    return {
        "id": record_id,
        "team": team,
        "kind": kind,
        "at": at,
        "minutes": minutes,
        "tags": tags,
    }


def _round_half_up_cents(total):
    """Round a non-negative Fraction to integer cents, ties away from zero."""
    scaled = total * 100
    num, den = scaled.numerator, scaled.denominator
    return (2 * num + den) // (2 * den)


def _format_cents(cents):
    sign = "-" if cents < 0 else ""
    if cents < 0:
        cents = -cents
    whole, frac = divmod(cents, 100)
    return "%s%d.%02d" % (sign, whole, frac)


def _format_utc(dt):
    return "%04d-%02d-%02dT%02d:%02d:%02dZ" % (
        dt.year,
        dt.month,
        dt.day,
        dt.hour,
        dt.minute,
        dt.second,
    )


def build_output(input_path, output_path):
    invalid_lines = 0
    dropped_duplicates = 0
    # id -> kept record
    kept = {}

    with open(input_path, "r", encoding="utf-8-sig", newline=None) as fh:
        for raw_line in fh:
            if not raw_line.strip():
                continue
            try:
                obj = _loads(raw_line)
            except (ValueError, TypeError):
                invalid_lines += 1
                continue
            record = _validate(obj)
            if record is None:
                invalid_lines += 1
                continue

            record_id = record["id"]
            previous = kept.get(record_id)
            if previous is None:
                kept[record_id] = record
            else:
                dropped_duplicates += 1
                # Keep earliest instant; on equal instants, later occurrence wins.
                if record["at"] <= previous["at"]:
                    kept[record_id] = record

    teams = {}
    for record in kept.values():
        name = record["team"]
        entry = teams.get(name)
        if entry is None:
            entry = {
                "events": 0,
                "total": Fraction(0),
                "kind_counts": {"bug": 0, "feat": 0, "chore": 0},
                "latest": record["at"],
                "tags": set(),
            }
            teams[name] = entry
        entry["events"] += 1
        entry["total"] += record["minutes"]
        entry["kind_counts"][record["kind"]] += 1
        if record["at"] > entry["latest"]:
            entry["latest"] = record["at"]
        entry["tags"].update(record["tags"])

    team_names = sorted(teams)
    lines = []
    lines.append("{")
    lines.append('  "generated_by": "rollup-v1",')
    lines.append('  "teams": [')
    for index, name in enumerate(team_names):
        entry = teams[name]
        counts = entry["kind_counts"]
        pieces = [
            '"team": ' + json.dumps(name, ensure_ascii=False),
            '"events": %d' % entry["events"],
            '"total_minutes": '
            + _format_cents(_round_half_up_cents(entry["total"])),
            '"kind_counts": {"bug": %d, "feat": %d, "chore": %d}'
            % (counts["bug"], counts["feat"], counts["chore"]),
            '"latest_at": '
            + json.dumps(_format_utc(entry["latest"]), ensure_ascii=False),
            '"tags": '
            + json.dumps(sorted(entry["tags"]), ensure_ascii=False),
        ]
        suffix = "," if index < len(team_names) - 1 else ""
        lines.append("    {" + ", ".join(pieces) + "}" + suffix)
    lines.append("  ],")
    lines.append('  "invalid_lines": %d,' % invalid_lines)
    lines.append('  "dropped_duplicates": %d' % dropped_duplicates)
    lines.append("}")

    with open(output_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")


def main(argv):
    if len(argv) != 3:
        sys.stderr.write("usage: python rollup.py <input_jsonl> <output_json>\n")
        return 2
    build_output(argv[1], argv[2])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
