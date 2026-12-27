Implemented `normalize.py` at the workspace root per `SPEC.md`.

It handles:
- CSV parsing with quoted fields, embedded commas, blank lines, and surrounding whitespace
- Validation and normalization of `id`, `name`, `email`, `score`, and `tags`
- Decimal score validation with round-half-up to two decimal places
- Skipping invalid rows without affecting duplicate resolution
- Duplicate resolution by greatest score, preferring the later row on ties
- Sorted JSON output with JSON numeric scores and exact required keys
- UTF-8 I/O using only the Python standard library
- Exit code `0` on success

No extra files were left in the workspace.