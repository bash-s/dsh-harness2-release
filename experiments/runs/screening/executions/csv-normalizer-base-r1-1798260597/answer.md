Implemented `normalize.py` per `SPEC.md`:

- Parses UTF-8 CSV with quoted fields and blank lines.
- Validates/normalizes `id`, `name`, `email`, `score`, and `tags`.
- Uses `Decimal` with round-half-up to two decimal places.
- Skips invalid rows, resolves duplicate IDs by greatest numeric score (later wins ties), and counts dropped duplicates.
- Writes the required sorted UTF-8 JSON structure using only the Python standard library.

The workspace contains only the original files plus `normalize.py`. Note: shell execution was unavailable due to a Windows sandbox ACL provisioning error, so verification was done by code review rather than runtime testing.