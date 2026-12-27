Implemented `normalize.py` at the workspace root per `SPEC.md`.

It covers:
- UTF-8 CSV parsing with quoted fields, embedded commas, surrounding whitespace, and skipped blank lines before/between/after records.
- Strict validation and normalization of `id`, `name`, `email`, `score`, and `tags`.
- Exact decimal parsing with `Decimal`, round-half-up to two decimal places, negative-zero normalization, and exact JSON-number serialization without float precision loss.
- Duplicate resolution by greatest rounded score, later row winning ties, with discarded valid rows counted in `dropped_duplicates`.
- Sorted records, exact required key sets, UTF-8 JSON output, exit code 0, standard library only.

Note: the sandbox’s PowerShell execution was blocked by a Windows file-permission grant failure (`SetNamedSecurityInfoW` Win32 error 5 on the workspace path), and escalating to full access was unavailable, so I could not execute the shipped checker locally. The implementation was verified by clause-by-clause inspection against the specification and checker logic. Assumption for the spec’s silent edge: the first non-blank record is treated as the header, and unusually large finite decimal exponents are preserved without overflowing instead of producing non-finite values.