# CSV normalizer specification

Write `normalize.py` in the workspace root. It is run as:

```
python normalize.py <input_csv> <output_json>
```

The input is a UTF-8 CSV file with the exact header `id,name,email,score,tags`.
It may contain quoted fields, commas inside quoted fields, blank lines, and values with surrounding whitespace.

A blank line contains only whitespace (spaces or tabs) and no comma. Blank lines may occur anywhere
in the file, including before the header; the first non-blank record is the header. A record whose
fields are all empty (for example a line containing just commas) is a data row, not a blank line,
and is invalid because its `id` is empty.

Normalize every non-blank data row as follows:

1. `id`: strip surrounding whitespace. It must match `^[A-Z]{2}-[0-9]{3}$`. Otherwise the row is invalid.
2. `name`: strip, then collapse every run of whitespace (spaces, tabs) to one space. Empty after that => invalid.
3. `email`: strip and lowercase. It must contain exactly one `@`; both sides must be non-empty;
   the domain must contain a `.` and must not contain whitespace or another `@`. Otherwise invalid.
4. `score`: strip. It must be a finite decimal number, written in ordinary decimal notation or
   scientific notation, with an optional sign (for example `7`, `-2.5`, `+3.125`, `.5`, `1e3`,
   `-1.2E-4`). Reject NaN/Infinity and non-numeric text. There is no upper bound on the magnitude
   or number of significant digits: accept arbitrarily large finite decimal values without
   crashing or losing exactness. Use exact decimal arithmetic to round to exactly two decimal
   places with round-half-up (so `1.005` -> `1.01` and `-1.005` -> `-1.01`). The emitted JSON
   number must have exactly that rounded decimal value, even when it is too large for a binary
   float to represent exactly. Invalid => invalid row.
5. `tags`: split on `;`, strip each piece, lowercase it, drop empty pieces, remove duplicates,
   sort the remaining tags ascending, and join them with `|`. No tags => empty string.

Invalid rows are skipped. They do not participate in duplicate resolution.

Among valid rows with the same `id`, keep exactly one: the one with the greatest numeric `score`.
If scores are numerically equal, keep the later such row in input order. Each valid row that is
discarded because a later (or better) row wins is counted as a duplicate.

Write a UTF-8 JSON file to `<output_json>` with exactly these top-level keys:

```
{
  "records": [...],
  "skipped_invalid": <int>,
  "dropped_duplicates": <int>
}
```

- `records` is sorted ascending by `id`. Each record has exactly these keys:
  `id`, `name`, `email`, `score`, `tags`.
  `score` is a JSON number (not a string) equal to the rounded two-decimal value;
  display may omit trailing zeroes. `tags` is the joined string described above.
- `skipped_invalid` is the number of invalid data rows.
- `dropped_duplicates` is the number of valid rows discarded by the duplicate rule.

The command must exit with code 0 on success, create the output file, and use no third-party packages.
Do not leave any extra files in the workspace other than `normalize.py` and the original `SPEC.md`.
