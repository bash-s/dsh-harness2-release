Implemented `rollup.py` at the workspace root according to `SPEC.md`.

Key behaviors covered:
- Skips blank/whitespace-only lines and counts invalid JSON/invalid records.
- Validates `id`, normalized `team`, normalized `kind`, ISO-8601 `at` with explicit UTC offset/`Z`, finite non-negative numeric `minutes`, and optional string-array `tags`.
- Deduplicates valid records by `id`, keeping the earliest timestamp instant and the later occurrence on equal instants.
- Aggregates per-team event counts, kind counts, unique normalized tags, latest UTC timestamp, and exact `total_minutes` with round-half-up to two decimals.
- Writes the required UTF-8 JSON structure using only the Python standard library and exits 0 on success.

Note: shell execution was blocked by the Windows sandbox workspace permission error (`Win32Error 5`), so the implementation was verified by inspection rather than execution. Only `rollup.py` was added; no extra files remain.