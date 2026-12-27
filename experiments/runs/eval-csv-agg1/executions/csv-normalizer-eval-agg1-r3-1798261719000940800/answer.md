Implemented `normalize.py` at the workspace root per `SPEC.md`:

- Standard-library only (`csv`, `json`, `re`, `decimal`).
- Handles quoted fields, commas inside quotes, blank/whitespace-only lines, and UTF-8 input.
- Validates `id`, normalized `name`, `email`, finite decimal `score` with `ROUND_HALF_UP` rounding to two decimals, and normalized sorted/deduplicated `tags`.
- Skips invalid rows and counts them in `skipped_invalid`; resolves duplicate `id` rows by highest rounded score, keeping the later row on ties, with counts in `dropped_duplicates`.
- Emits records sorted by `id` with exact required keys and emits `score` as a JSON number.

Workspace check shows only the original supplied/harness files plus `normalize.py`; no scratch files remain.

Note: I could not execute the selftest runner because command execution was blocked by a Windows workspace permission setup failure (`grantWrite` on the workspace) and no approval channel was available for the permission-repair escalation.