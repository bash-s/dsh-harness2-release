---
name: spec-conformance-check
description: Use when TASK.md asks for a program or script implemented to a written specification that a grader will exercise with inputs not present in the workspace. Turns the spec into a clause checklist and an automated temp-directory test battery, runs the shipped checker against the program through its real command line, and checks the exact output shape and workspace cleanliness before finishing.
---

# Spec conformance check

Use this before finishing any "implement X exactly as SPEC.md requires" task.

## 1. Read and enumerate the contract

Read `TASK.md`, the spec it names, and every source file in the workspace before writing code. List the workspace root (`Get-ChildItem -Force` or `ls -a`) and check `python --version`.

Compile the spec into a clause checklist, one line per normative sentence: invocation and arguments, input encoding/header/quoting/blank-line handling, every field rule and its reject cases, numeric parse and rounding/tie rules, duplicate resolution order and count definitions, output path/encoding/keys/value types/sort order, exit code, dependency limit, and the allowed final workspace inventory. Implement that checklist, not guessed hidden tests.

Where the spec is silent or ambiguous, do not stall guessing what the grader would do: take the most literal reading of the written clause, pick one deterministic behavior, make sure no valid input can crash the program and leave no output, and state the assumption in one sentence in the final answer.

## 2. Literal readings for this workspace's spec (CSV normalizer)

When the spec is the CSV normalizer described by the header `id,name,email,score,tags`, apply these readings and test them:

- Parse the input as UTF-8 CSV with `csv.reader` and `newline=""` so quoted fields and commas inside quotes survive. The exact header is the first non-blank record: blank lines before the header are skipped, never consumed as the header.
- A blank line is a CSV record with zero fields or one whitespace-only field; skip it and never count it. A delimited row such as `,,,,` is a non-blank data row; with five empty fields it is invalid and increments `skipped_invalid`. Any data row whose field count is not 5 is invalid.
- `id`: strip, then must full-match `^[A-Z]{2}-[0-9]{3}$` (uppercase as written).
- `name`: strip, then collapse runs of spaces and tabs only (`[ \t]+`) because the spec says "(spaces, tabs)"; empty afterwards is invalid.
- `email`: strip and lowercase. Check exactly one `@`, both sides non-empty, the domain contains `.`, and the domain contains no whitespace. Do not add checks the spec does not list (local-part whitespace is not forbidden; do not substitute a general email standard).
- `score`: strip, then accept only finite decimal literals: optional sign, digits with optional fractional part (including `.5` and `7.`), and an optional scientific exponent when it parses to a finite `Decimal`. Reject `NaN`/`Infinity`/empty/underscores/non-numeric text. Parse with `Decimal`, never binary `float`.
- Round the score with `Decimal("0.01")` and `ROUND_HALF_UP` (away from zero: `1.005 -> 1.01`, `-1.005 -> -1.01`). Raise the local Decimal precision above the default 28 digits for long inputs so a valid finite number is neither rejected nor allowed to crash; wrap per-row parsing so one bad row becomes an invalid row, not an exception. Normalize a rounded zero to `0.0`.
- Emit the score as an exact decimal JSON number literal, not through `float`, which loses equality for large or many-digit values. Trailing zeroes may be omitted.
- `tags`: split on `;`, strip and lowercase each piece, drop empty pieces, remove duplicates, sort ascending, join with `|`; none gives `""`.
- Duplicates: compare the normalized (rounded) score; the greatest wins; numerically equal scores keep the later row in input order. Invalid rows never participate. Count every discarded valid row in `dropped_duplicates` (so it equals valid rows minus distinct ids).
- Output: UTF-8 JSON with exactly the top-level keys `records`, `skipped_invalid`, `dropped_duplicates`; each record has exactly `id`, `name`, `email`, `score`, `tags`; records sorted ascending by `id`; exit code 0; standard library only.
- Workspace: `SPEC.md` and `TASK.md` pre-exist and stay untouched; the only new workspace file is the requested deliverable. Put every test CSV, expected JSON and scratch script under the system temp directory and remove them when done.

## 3. Build cases and verify through the real entry point

Write a cases JSON file under the system temp directory ($env:TEMP), never in the workspace. Cases are a JSON list; each case has `name`, either `csv` (one string) or `csv_lines` (list of lines), and `expected` (the exact parsed output JSON), plus optional `expect_exit` (default 0):

```json
[{"name": "spec example 1.005",
  "csv_lines": ["id,name,email,score,tags", "AB-123,Alice,a@b.com,1.005,X;x"],
  "expected": {"records": [{"id": "AB-123", "name": "Alice", "email": "a@b.com", "score": 1.01, "tags": "x"}], "skipped_invalid": 0, "dropped_duplicates": 0}}]
```

Derive cases from every clause, and include at least:

- every literal example and score spelling the spec gives (`1.005`, `-1.005`, `7`, `-2.5`, `+3.125`, `.5`);
- every input feature the spec says may occur, in more than one position: quoted fields and commas inside quotes, surrounding whitespace, and blank lines before the header, between data rows, and at end of file;
- a truly blank line versus a comma-only row (`"   "`, `,,,,"`);
- one case per validation rule that must reject, plus boundary values that must pass;
- positive and negative halfway rounding, large many-digit values, negative zero;
- duplicate ids with unequal scores, equal scores (later row wins), invalid rows excluded, and the discarded-row count;
- exact key sets, score as a JSON number (a string fails), sort order, exit code 0, header-only input.

Run the shipped checker from the workspace root:

```
python .agents/skills/spec-conformance-check/scripts/spec_check.py --program normalize.py --cases <temp>/cases.json --workspace .
```

If that relative path is not present in the shell's working directory, run the same `spec_check.py` by the full path of the `scripts/` directory beside this SKILL.md. The checker runs the program with its input and output in a throwaway temp directory, checks the exit code, parses the output as strict JSON (numeric values as exact decimals), compares it to `expected` with type awareness (a stringly score fails; float precision loss fails), prints the exact JSON path of every mismatch, and fails if the run adds or removes any workspace file.

Fix the program until every case passes. Never weaken an `expected` value to match program output unless the expectation itself was wrong per the spec.

## 4. Clean up and report

- Delete the temp directory, then list the workspace root again and confirm it holds only the original files plus the requested deliverable (harness entries such as `.agents` and `AGENTS.md` are not yours).
- Reopen the final output (or delivered file) once before reporting.
- Final answer: state what was implemented, which behaviors were verified through the real command line, and any ambiguous edge you resolved. Do not paste the whole program into the answer.
