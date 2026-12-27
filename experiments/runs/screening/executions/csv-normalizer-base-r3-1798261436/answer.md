Implemented `normalize.py` at the workspace root according to `SPEC.md`, covering:

- CSV parsing with quoted fields, commas, blank lines, and whitespace trimming
- ID, name, email, score, and tags normalization
- Exact decimal rounding with `ROUND_HALF_UP`
- Invalid-row counting and skipped rows excluded from duplicate resolution
- Duplicate resolution by highest rounded score, keeping the later row on ties
- Sorted JSON output with the exact required schema and numeric scores
- UTF-8 input/output and no third-party dependencies

Only `normalize.py` was added to the workspace.