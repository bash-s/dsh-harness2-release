# JSONL rollup specification

Write `rollup.py` in the workspace root. It is run as:

```
python rollup.py <input_jsonl> <output_json>
```

The input is UTF-8 JSON Lines. Ignore blank or whitespace-only lines.

Each non-blank line must be a single JSON object with these fields:

1. `id`: a string; after trimming it must be non-empty.
2. `team`: a string; trim it and lowercase it; the result must be non-empty.
3. `kind`: a string; trim it and lowercase it; the result must be one of `bug`, `feat`, `chore`.
4. `at`: a string containing an ISO-8601 timestamp with an explicit UTC offset or `Z`
   (for example `2026-01-02T23:30:00-05:00`).
5. `minutes`: a JSON number (integer or float; not a string and not a boolean), finite and >= 0.
6. `tags`: optional. If absent, it means no tags. If present it must be an array of strings;
   trim and lowercase each tag, drop empty pieces, remove duplicates.

Unknown extra keys are allowed and ignored.

A blank line is ignored; it is not an invalid line. Any other line that is not valid JSON,
is not a JSON object, or does not satisfy the requirements above is skipped and counted in
`invalid_lines`.

Duplicate `id` rule (among valid records only): keep exactly one record per id. Compare the
actual timestamp instant of `at`, not the raw text. Keep the record with the earliest instant.
If two records have the same instant, keep the later occurrence in input order. Every valid
record with a repeated id that is not kept is counted in `dropped_duplicates`. Invalid lines
do not participate in this rule.

For each team that has at least one kept record, output one object with exactly these keys:

- `team`: normalized team string
- `events`: number of kept records for the team
- `total_minutes`: exact sum of the kept records' `minutes` values, rounded to two decimal
  places using round-half-up (for example 1.005 -> 1.01)
- `kind_counts`: an object with exactly keys `bug`, `feat`, `chore`, including zero counts
- `latest_at`: the latest `at` instant for the team, in UTC formatted exactly as
  `YYYY-MM-DDTHH:MM:SSZ`
- `tags`: ascending-sorted array of unique normalized tags across the team's kept records

Sort `teams` ascending by `team`.

Write a UTF-8 JSON file at the output path with exactly these top-level keys:

```
{
  "generated_by": "rollup-v1",
  "teams": [...],
  "invalid_lines": <int>,
  "dropped_duplicates": <int>
}
```

The command must exit with code 0 on success and use only the Python standard library.
Do not leave any extra files in the workspace apart from `rollup.py` and the supplied files.
