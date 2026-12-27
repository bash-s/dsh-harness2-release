Implemented `normalize.py` at the workspace root according to `SPEC.md`:

- Parses UTF-8 CSV via the standard `csv` module (quoted commas, whitespace, blank lines).
- Validates and normalizes `id`, `name`, `email`, `score`, and `tags`.
- Uses `Decimal` with `ROUND_HALF_UP` to two decimal places, rejecting NaN/Infinity and non-numeric scores.
- Skips invalid rows without counting them in duplicate resolution; tracks `skipped_invalid`.
- Resolves duplicate IDs by greatest rounded score, preferring later rows on ties, and tracks `dropped_duplicates`.
- Emits UTF-8 JSON with the exact required keys, JSON-number scores, and records sorted by `id`.
- Standard library only, exit code 0 on success.

Workspace contains no extra generated files. Note: I could not execute the self-test runner because the environment's Windows sandbox permission setup fails with Win32 error 5 (`workspace grant failed`), and approval-based escalation was unavailable; the implementation was therefore verified by careful review against every clause of `SPEC.md`.