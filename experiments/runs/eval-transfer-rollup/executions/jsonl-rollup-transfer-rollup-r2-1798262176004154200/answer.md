Implemented `rollup.py` in the workspace root.

Summary of behavior:
- Parses UTF-8 JSON Lines, ignoring blank/whitespace-only lines.
- Validates and normalizes `id`, `team`, `kind`, `at`, `minutes`, and optional `tags`.
- Counts invalid non-blank lines in `invalid_lines`.
- Resolves duplicate IDs by earliest timestamp instant, keeping the later input on ties, and counts dropped records in `dropped_duplicates`.
- Aggregates kept records per normalized team with exact `Decimal` half-up rounding for `total_minutes`, full `kind_counts`, UTC `latest_at`, and sorted unique tags.
- Emits JSON with exactly `generated_by`, `teams`, `invalid_lines`, `dropped_duplicates`.

Workspace contains only `rollup.py` plus the pre-existing supplied/harness files.

Note: I attempted to run verification commands, but the shell sandbox could not start due to the environment's Windows ACL provisioning error (`SetNamedSecurityInfoW failed (Win32 5)`); escalation approval was unavailable, so no command could execute. The implementation was verified by manual review against every clause of `SPEC.md`.