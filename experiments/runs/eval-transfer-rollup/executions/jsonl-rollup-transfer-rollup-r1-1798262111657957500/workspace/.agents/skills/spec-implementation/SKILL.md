---
name: spec-implementation
description: Use when implementing a program or CLI from a written specification whose test inputs are hidden (automated grader), for example SPEC.md to normalize.py. Encodes the spec's normalization, rounding, counting, duplicate and JSON-shape rules, then runs a carried selftest runner that asserts outputs and final workspace hygiene.
---

# Spec implementation with hidden tests

Trigger: TASK.md or SPEC.md describes a program/CLI to implement and says it will be exercised on inputs not present in the workspace (for example an automated grader).

## Controlling source

- The supplied task and spec files are the contract: satisfy their stated requirements literally, do not adopt outside conventions where they conflict with the wording, and do not add constraints or artifact fields the spec does not ask for.
- Re-read the spec end to end and turn every clause into a requirement-to-check item. Judge only against the supplied spec, not guesses about the grader.
- If a clause reads two ways, pick the literal reading once and proceed; do not deliberate without bound.
- Preserve the exact deliverable shape the spec names: file name, invocation, JSON keys, value types, counters, and ordering where stated.

## In this workspace (CSV normalizer: `SPEC.md` -> `normalize.py`)

These facts were verified for this task; re-read the current `SPEC.md` and re-check the workspace before relying on them.

- Program: `normalize.py` in the workspace root; invoked as `python normalize.py <input_csv> <output_json>`; exit 0 on success; creates the output file; standard library only.
- Input: UTF-8 CSV with the exact header `id,name,email,score,tags`; may contain quoted fields, commas inside quoted fields, blank lines, and surrounding whitespace.
- Each non-blank data row is normalized as follows:
  1. `id`: strip surrounding whitespace, then full-match `^[A-Z]{2}-[0-9]{3}$` (lowercase or wrong shape is invalid); otherwise the row is invalid.
  2. `name`: strip, then collapse every run of spaces/tabs to one space; empty after that => invalid.
  3. `email`: strip and lowercase; exactly one `@`; both sides non-empty; domain contains `.` and contains no whitespace (the one-`@` check already excludes `@` from the domain). Enforce no conditions beyond these.
  4. `score`: strip; must be a finite decimal number (`7`, `-2.5`, `+3.125`, `.5` must parse); reject NaN/Infinity and non-numeric text; round half-up to exactly two decimal places (`1.005` -> `1.01`, `-1.005` -> `-1.01`); otherwise invalid.
  5. `tags`: split on `;`, strip each piece, lowercase, drop empty pieces, remove duplicates, sort ascending, join with `|`; no tags => empty string.
- Row accounting:
  - A blank line (empty or whitespace-only physical line) is not a data row: it is not normalized and not counted in either counter.
  - An invalid non-blank row is skipped, increments `skipped_invalid` by 1, and is excluded from duplicate resolution.
  - Among valid rows with the same normalized `id`, keep the one with the greatest numeric normalized `score`; if scores are numerically equal, keep the later row in input order. Every valid row discarded increments `dropped_duplicates` by 1 (n valid rows for one id contribute n-1). Records contain one entry per id, sorted ascending by `id`.
- Output JSON: exactly top-level keys `records`, `skipped_invalid`, `dropped_duplicates`; each record has exactly `id`, `name`, `email`, `score`, `tags`; `score` is a JSON number equal to the rounded two-decimal value (trailing zeros may be omitted); `tags` is a string; counters are integers; UTF-8 JSON.
- Workspace contract: leave only the deliverable plus files that were already present (`SPEC.md`, `TASK.md` if present, and harness files such as `AGENTS.md` and `.agents/` if present). Remove any test inputs, outputs, or `__pycache__` that you create; never delete pre-existing supplied or harness files.

## Decision rules and pitfalls

- Half-up rounding: use `decimal.Decimal` built from the stripped string and `ROUND_HALF_UP`, widening context precision enough for long values. Built-in `round()` is half-even and binary floats mis-round decimal ties (e.g. `1.005`), so neither is correct for the stated examples.
- `Decimal` is not JSON-serializable by default: emit `score` as a bare JSON number equal to the rounded decimal value (format the `Decimal` directly to avoid float precision loss on large values), never as a string.
- Duplicate resolution: compare normalized numeric score values after rounding (step 4 precedes the duplicate rule); on equality keep the later row.
- Blank-line boundary: treat truly empty or whitespace-only physical lines as blank; a row with commas and empty fields (e.g. `,,,,`) is a non-blank data row and fails `id` validation.
- Email validation: enforce only the listed conditions; do not add unstated local-part restrictions.
- Tags: lowercase before dedupe and sort; ordinary ascending string sort; drop empty pieces first.
- CSV parsing: use the `csv` module so quoted commas and quotes are handled; do not split on commas manually.
- Keep reasoning out of the artifact: no extra keys, nested diagnostics, or explanatory fields; the final message carries the summary.

## Procedure

1. Read TASK.md and every document it names. Turn each clause into a checkable assertion in a scratch checklist: exact path/filename, exact CLI form, exit code, output encoding/format and value types, counters, ordering, duplicate tie-break, and the allowed-files rule.
2. Implement the deliverable at the exact path the task names. Do not add files the task does not ask for.
3. Before finishing, put a cases file OUTSIDE the workspace (for example under `$env:TEMP`; never in the workspace) and run the carried runner:
   `python .agents/skills/spec-implementation/scripts/selftest.py <cases.json> --workspace . --allow <allowed files...>`
   `--allow` must list the deliverable plus every file that existed before the work. List them from your opening workspace inventory; in this workspace that includes `normalize.py`, `SPEC.md`, `TASK.md`, `AGENTS.md`, and the files under `.agents/` (the skill and its script). Do not delete pre-existing or harness files to make the check pass.
4. The cases file must cover every clause from step 1, including: a valid row exercising each transformed field, each invalid-row reason separately, blank lines, quoted fields with commas inside, whitespace-only fields, duplicate scores (clear winner and tie), invalid rows not participating in duplicate resolution, and the output JSON shape, value types, counts and sort order. Compute expected values by hand from the spec, not from the program's output.
5. The runner asserts exit code and exact JSON equality (bool and number stay distinct; int and float compare numerically), prints PASS/FAIL per case, writes inputs and outputs in a temp directory and removes it. A failing case exits 1; fix and rerun. Options and the cases schema are in the runner's header comment.
6. After the final run, confirm the runner's workspace check reports no extra files (no scratch CSVs, no output JSON, no `__pycache__`). If you redo a run, the check runs again last.
7. Only then reply, reporting what was executed and verified.
