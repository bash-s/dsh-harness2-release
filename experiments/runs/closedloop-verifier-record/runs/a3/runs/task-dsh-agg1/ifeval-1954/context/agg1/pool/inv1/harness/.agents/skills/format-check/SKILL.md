---
name: format-check
description: Run before finishing when TASK.md constrains the response format (paragraph, sentence or word counts, required opening or first words, required or forbidden strings, exact casing, punctuation or paragraph separators). Re-opens the delivered file and mechanically verifies every explicit constraint with the bundled check_text_constraints.py helper.
---

# Format self-check

Trigger: TASK.md contains any explicit constraint on the shape, length, wording or
formatting of the written response, or names the file whose content is evaluated
(for example "exactly 7 paragraphs", "the last paragraph must start with the word
'Summary'", "Each paragraph should be separated by two new lines", "no commas",
"at most 100 words"). Run this before replying or declaring the task done.

A successful write call does not establish that the file satisfies the task. The
file content is the deliverable; the chat confirmation is not.

## Procedure

1. Read TASK.md again. Turn every explicit constraint into one checklist item,
   quoted verbatim, and note the exact output path TASK.md names (for this task
   family: `answer.md` in the workspace root).
2. Write the deliverable.
3. Re-open the delivered file from disk and verify each checklist item
   mechanically. Use the bundled helper for text constraints:

   ```
   python .agents/skills/format-check/scripts/check_text_constraints.py answer.md --paragraphs 7 --first-word 7=Summary
   ```

   The helper prints `PASS`/`FAIL` with the observed value for each check and
   exits 1 if any check fails. It never modifies the file. Options:
   `--paragraphs N`, `--separator blank|asterisks`, `--first-word N=WORD`
   (1-based paragraph; repeatable), `--min-words N`, `--max-words N`,
   `--contains TEXT` (repeatable), `--forbidden TEXT` (repeatable).
   Pass only the constraints TASK.md actually states.
4. For a constraint the helper has no flag for (exact casing, a required heading,
   a specific number of sentences, JSON validity, etc.), check it with a short
   Python one-liner on the file read from disk and print the observed value.
5. If any check fails, fix the file and re-run the helper until every check
   passes.

## Close calls that decide whether the file passes

- "starts with the word X", "the first word is X", "begins with X" means the
  paragraph's first whitespace-delimited token must equal X exactly. Do not glue
  punctuation to X: `Summary:` or `Summary.` makes the token `Summary:` and does
  not start with the word `Summary`. Write `Summary` followed by a space and
  then the rest of the sentence. Quotation marks in TASK.md around a required
  word are delimiters, not characters to reproduce.
- Satisfy all constraints at once. If the task also requires all lowercase, the
  required word itself is lowercased (`summary ...`); if the task fixes the
  word's casing (`Summary`), keep that casing. Apply the task's case, punctuation
  and quoting rules to the required word itself rather than reproducing the
  prompt's spelling at the cost of another constraint.
- Follow the separator TASK.md names. "two new lines" means `\n\n` (exactly one
  blank line) between paragraphs: no single-newline separators, no triple
  newline, no blank line before the first paragraph, and at most one trailing
  newline after the last paragraph.
- Count paragraphs only after splitting on the named separator; a blank line at
  the start or end is an extra empty paragraph.
- When the task says the file content is evaluated, every format constraint
  applies to the file, not to the chat reply.
