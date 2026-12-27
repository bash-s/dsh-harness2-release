Implemented `normalize.py` at the workspace root per `SPEC.md`, using only the standard library.

What it does:
- Parses UTF-8 CSV with `csv.reader` and `newline=""`, skips blank lines before the header and between rows, and treats the first non-blank record as the header.
- Validates `id`, normalizes `name` (spaces/tabs collapsed), validates/normalizes `email`, parses finite decimal `score` with `Decimal` and rounds half-up to two decimals, and normalizes/deduplicates/sorts `tags`.
- Skips invalid rows, counts them in `skipped_invalid`, resolves duplicate ids by greatest rounded score with later-row tie-breaking, counts discarded valid rows in `dropped_duplicates`, and emits exact decimal score literals as JSON numbers.
- Writes UTF-8 JSON sorted by `id` with exactly the required keys and exits 0.

Edge assumptions resolved literally from the spec: only spaces and tabs are collapsed in names; `.5`, `7.`, `+3.125`, and scientific notation are accepted; `NaN`/`Infinity` are rejected; rounded zero including negative zero is emitted as `0.0`; a blank record is zero fields or one whitespace-only field, while `,,,,` is an invalid five-field row.

Note: I could not execute the spec-conformance checker because the Windows sandbox failed to provision workspace permissions (`Win32Error 5` granting write access to the workspace) and escalation approval was unavailable; the deliverable was still written and re-read successfully, and the workspace contains only the original files plus `normalize.py`.