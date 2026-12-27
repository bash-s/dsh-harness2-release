Implemented `normalize.py` in the workspace root per `SPEC.md`.

It covers:
- UTF-8 CSV parsing via `csv` with quoted fields, embedded commas, blank/whitespace-only line skipping, and surrounding whitespace handling.
- Exact validation and normalization rules for `id`, `name`, `email`, `score` (Decimal, finite-only, half-up rounding to two decimals), and `tags` (split, lowercase, dedupe, sort, join).
- Invalid-row counting, duplicate resolution by normalized `score` with later-row tie-breaking, and `records` sorted ascending by `id`.
- Exact JSON output shape with numeric `score` values and integer counters.
- Standard library only; exits 0 on success.

Workspace hygiene was checked: only `normalize.py` was added; no test inputs, outputs, or `__pycache__` remain.

Runtime selftest execution could not be performed because every PowerShell invocation was blocked before command execution by the host sandbox failing to provision Windows ACL write permissions on the workspace root (`SetNamedSecurityInfoW failed`), and the wider-access approval channel was unavailable.