Implemented `normalize.py` at the workspace root per `SPEC.md`:

- Parses UTF-8 CSV with `csv.reader`, skipping blank/whitespace-only lines and the header.
- Validates each row: `id` pattern, collapsed `name`, email rules, strict finite decimal `score` with exact `Decimal` round-half-up to 2 places (including negative-half cases like `-1.005 -> -1.01`), and normalized sorted/deduplicated `tags`.
- Counts invalid rows in `skipped_invalid` and discards them from duplicate resolution.
- Resolves duplicates per `id` by greatest rounded score, preferring the later row on ties, counting all discarded valid rows in `dropped_duplicates`.
- Writes a sorted, exactly-keyed UTF-8 JSON document with numeric `score` values and no trailing-zero formatting issues.
- Uses only the Python standard library and exits with code 0 on success.

Note: the command sandbox could not provision its Windows workspace ACL in this session, so I verified the implementation by close code review rather than executing it.