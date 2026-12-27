Implemented `normalize.py` at the workspace root according to `SPEC.md`.

Key behaviors covered:
- CSV parsing with quoted fields, embedded commas, blank lines, and surrounding whitespace (BOM-safe UTF-8).
- Validation and normalization of `id`, `name`, `email`, `score`, and `tags`.
- `Decimal`-based score parsing with finite-number checks and round-half-up to two decimal places.
- Duplicate resolution by greatest numeric score, keeping the later row on ties, with accurate `dropped_duplicates` counting.
- Sorted JSON output with exactly `records`, `skipped_invalid`, and `dropped_duplicates`.
- No extra files created in the workspace.