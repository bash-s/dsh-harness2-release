---
name: format-constraints
description: Extract and mechanically verify literal format constraints on a written deliverable (exact paragraph/sentence/word counts, required first or last words, separators, ordering). Use before finishing any task whose output must follow explicit formatting rules.
---

# Format-constraint verification

1. Re-read TASK.md and write down every explicit constraint as a literal predicate about the file that will be evaluated. Quote required words exactly.
2. Write the deliverable to the path the task names (for this task, `answer.md` in the workspace root).
3. Re-open the written file and verify each predicate with the bundled checker:
   `python .agents/skills/format-constraints/scripts/check_format.py answer.md --paragraphs 7 --separator two-newlines --first-word 7=Summary`
   Build the flags from step 1; omit a check only when the task has no such constraint.
4. If any check prints FAIL, fix the deliverable and rerun. Do not finish until the script exits 0.

Checker semantics:
- Paragraphs are separated by blank lines (two newlines); `--paragraphs N` requires exactly N non-empty paragraphs with no leading or trailing blank line.
- `--separator two-newlines` requires exactly two newlines between paragraphs (no triple newline).
- `--first-word K=WORD` requires paragraph K's first whitespace-delimited token to equal WORD exactly, case-sensitive. Attached punctuation (`Summary:`, `Summary,`) fails.
- Multiple `--first-word` flags are allowed.

Never weaken the checker or drop a constraint to make it pass; fix the text.
