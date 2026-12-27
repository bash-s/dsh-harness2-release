Implemented `rollup.py` at the workspace root according to `SPEC.md`.

It:
- Parses UTF-8 JSONL, ignores blank lines, and counts invalid lines.
- Validates and normalizes `id`, `team`, `kind`, timestamps, `minutes`, and `tags`.
- Deduplicates by trimmed `id`, keeping the earliest timestamp instant and preferring later ties.
- Aggregates per-team events, exact round-half-up minute totals, kind counts, latest UTC timestamp, and sorted unique tags.
- Writes the required top-level JSON structure with `generated_by`, `teams`, `invalid_lines`, and `dropped_duplicates`.
- Uses only the Python standard library.