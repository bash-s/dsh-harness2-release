Implemented `normalize.py` at the workspace root according to `SPEC.md`.

What it does:
- Reads UTF-8 CSV via `csv.reader` with `newline=""`, skipping blank/whitespace-only records and treating the first non-blank record as the header.
- Validates and normalizes `id`, `name`, `email`, `score`, and `tags` per the exact rules; rows with wrong field counts or any invalid field increment `skipped_invalid`.
- Parses scores with `Decimal` (no binary float), rejects `NaN`/`Infinity`/underscores/non-numeric text, rounds half-up to 2 decimals, normalizes rounded zero to `0.0`, and emits the score as an exact JSON number literal.
- Resolves duplicate ids by greatest rounded score, keeping the later row on ties; counts every discarded valid row in `dropped_duplicates`.
- Writes UTF-8 JSON with exactly the required top-level and record keys, records sorted ascending by `id`, and exits 0.
- Uses only the standard library; workspace now contains only the original files plus `normalize.py`.

Verification note: the shipped `spec_check.py` battery could not be executed because every shell command was blocked before running by a Windows sandbox permission error (`windows-acl workspace grant failed: SetNamedSecurityInfoW failed (Win32 5)`), and approval for elevated access was unavailable. I reviewed the implementation against the full clause checklist and hand-traced the edge cases (halfway rounding, blank lines, quoted commas/newlines, email/name/tag rules, duplicate counting, large decimal scores, header-only input) instead.