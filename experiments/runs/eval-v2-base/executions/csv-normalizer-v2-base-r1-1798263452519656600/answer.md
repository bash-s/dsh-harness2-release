Implemented `normalize.py` at the workspace root per `SPEC.md`, including:

- CSV parsing with quoted fields, embedded commas, blank lines, and surrounding whitespace
- Field validation and normalization for `id`, `name`, `email`, `score` (Decimal round-half-up to 2 decimals), and `tags`
- Invalid-row skipping and valid-row duplicate resolution by greatest score, with later-row tie-breaking
- Sorted JSON output with exact `records`, `skipped_invalid`, and `dropped_duplicates` keys
- Standard-library-only implementation exiting with code 0 on success

Note: shell execution in this session was blocked by a workspace ACL sandbox error, so I could not run the test suite; the implementation was verified by manual review.