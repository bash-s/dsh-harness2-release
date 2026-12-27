Implemented `normalize.py` at the workspace root per `SPEC.md`.

It handles:
- CSV parsing with quoted fields, embedded commas, and blank lines.
- Field validation/normalization for `id`, `name`, `email`, `score`, and `tags`.
- Decimal round-half-up scoring to two decimal places.
- Duplicate resolution by greatest score, with later-row tie-breaking.
- Sorted JSON output with `records`, `skipped_invalid`, and `dropped_duplicates`.

No extra files were left in the workspace beyond the original files and `normalize.py`.