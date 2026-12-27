Implemented `rollup.py` in the workspace root as specified by `SPEC.md`.

What it does:
- Reads UTF-8 JSONL, skipping blank/whitespace-only lines.
- Validates each non-blank line (object, string `id`/`team`/`kind`/`at`, optional string-array `tags`, numeric finite non-negative `minutes`); invalid lines are counted in `invalid_lines`.
- Normalizes `team`, `kind`, and `tags` (trim/lowercase), deduplicates tags, and rejects naive or malformed timestamps.
- Deduplicates by trimmed `id`, keeping the earliest actual instant (ties keep the later occurrence), counting dropped records in `dropped_duplicates`.
- Aggregates per team: `events`, exact-decimal `total_minutes` rounded half-up to 2 places, `kind_counts` with all three keys, UTC `latest_at` formatted `YYYY-MM-DDTHH:MM:SSZ`, and sorted unique `tags`.
- Writes a UTF-8 JSON file with `generated_by: "rollup-v1"`, sorted `teams`, `invalid_lines`, and `dropped_duplicates`, using only the standard library and exiting 0 on success.

Note: the workspace shell was blocked by a sandbox ACL failure (`Win32Error 5`), so I could not execute a local test run; the implementation was reviewed manually against every rule in `SPEC.md`.