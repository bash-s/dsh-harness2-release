Implemented `rollup.py` at the workspace root per `SPEC.md`.

Key behaviors implemented:
- UTF-8 JSONL parsing with blank-line ignoring
- Full validation of `id`, `team`, `kind`, `at`, `minutes`, and optional `tags`
- Unknown extra keys ignored
- Duplicate resolution by actual timestamp instant, earliest wins, later row wins on ties
- Per-team aggregation with exact decimal sums and round-half-up to two decimals
- UTC `latest_at` formatting as `YYYY-MM-DDTHH:MM:SSZ`
- Sorted teams and sorted unique normalized tags
- Exact top-level output shape with `generated_by: "rollup-v1"`

The workspace contains only `rollup.py` plus the pre-existing supplied/harness files. I could not run the local selftest runner because every command execution failed at sandbox setup (`windows-acl workspace grant failed: Win32Error: SetNamedSecurityInfoW failed (Win32 5)`), and approval for an unconfined repair was unavailable.