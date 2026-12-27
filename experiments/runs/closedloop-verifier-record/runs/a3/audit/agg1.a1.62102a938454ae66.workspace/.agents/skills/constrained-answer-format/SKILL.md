---
name: constrained-answer-format
description: Use when TASK.md constrains the written response's format - an exact number of paragraphs, a named paragraph that must start with a given word or phrase, a required paragraph separator, word/character/sentence counts, required or forbidden strings, exact casing or punctuation, or a fixed answer file. Re-opens the delivered file and mechanically verifies every explicit constraint with the bundled check_text_constraints.py helper.
---

# Format-constrained answer delivery

Trigger: TASK.md contains any explicit constraint on the shape, length, wording or
formatting of the written response, or names the file whose content is evaluated
(for example "exactly 7 paragraphs", "the last paragraph must start with the word
'Summary'", "Each paragraph should be separated by two new lines", "no commas",
"at most 100 words"). Run this before replying or declaring the task done.

A successful write call does not establish that the file satisfies the task. The
file content is the deliverable; the chat confirmation is not.

## What the deliverable is
- The content of the file the task names (for example `answer.md` in the workspace root) is the response that gets evaluated.
- The chat reply is only the short confirmation the task asks for. Never put the answer in the reply with a stub in the file, and never add the confirmation, a title, a note or any meta-commentary to the file.
- File content is the answer only, in the requested order: nothing before the first paragraph, nothing after the last.

## Procedure
1. Read TASK.md again. Copy every explicit constraint out verbatim and turn it into one testable line:
   - paragraph count ("exactly 7 paragraphs") -> number of blocks == 7
   - required opening of a named paragraph ("the last paragraph must start with the word X") -> `block[index].split()[0] == X`
   - separator ("separated by two new lines") -> blocks joined by `"\n\n"` (one blank line); LF only, no `\r`; no leading blank line; no extra blank lines at end
   - any other limit (word/character/sentence count, case, banned words, file path)
   Note the exact output path TASK.md names.
2. Write the deliverable.
3. Re-open the delivered file from disk and verify each checklist item mechanically. Use the bundled helper for text constraints:

   ```
   python .agents/skills/constrained-answer-format/scripts/check_text_constraints.py answer.md --paragraphs 7 --first-word 7=Summary
   ```

   The helper prints `PASS`/`FAIL` with the observed value for each check and exits 1 if any check fails. It never modifies the file. Options: `--paragraphs N`, `--separator blank|asterisks`, `--first-word N=WORD` (1-based paragraph; repeatable), `--min-words N`, `--max-words N`, `--contains TEXT` (repeatable), `--forbidden TEXT` (repeatable). Pass only the constraints TASK.md actually states; never pass a flag that changes the required shape.
4. For a constraint the helper has no flag for (exact casing, a required heading, a specific number of sentences, JSON validity, etc.), check it with a short Python one-liner on the file read from disk and print the observed value.
5. If any check fails, fix the file and re-run the helper until every check passes. Then confirm the checked path is the exact path the task named.

## Close calls that decide whether the file passes
- "starts with the word X", "the first word is X", "begins with X" means the paragraph's first whitespace-delimited token must equal X exactly. Do not glue punctuation to X: `Summary:` or `Summary.` makes the token `Summary:` and does not start with the word `Summary`. Write `Summary` followed by a space and then the rest of the sentence. Quotation marks in TASK.md around a required word are delimiters, not characters to reproduce. A glance at the opening characters is not a check: `Summary:` looks right and fails. The same applies to an opening phrase: its words must be the first tokens of the paragraph.
- Satisfy all constraints at once. If the task also requires all lowercase, the required word itself is lowercased (`summary ...`); if the task fixes the word's casing (`Summary`), keep that casing. Apply the task's case, punctuation and quoting rules to the required word itself rather than reproducing the prompt's spelling at the cost of another constraint.
- Follow the separator TASK.md names. "two new lines" means `\n\n` (exactly one blank line) between paragraphs: no single-newline separators, no triple newline, no blank line before the first paragraph, and at most one trailing newline after the last paragraph.
- Count paragraphs only after splitting on the named separator; a blank line at the start or end is an extra empty paragraph. Do not number, title or bold the paragraphs, do not use markdown lists or headings, and never leave a blank line inside a paragraph (it creates an extra, empty block).
- When the task says the file content is evaluated, every format constraint applies to the file, not to the chat reply.

## Fit the content to the fixed budget
- Plan one distinct point per paragraph so the exact count is met with real content, not filler or a sentence split in two.
- If one paragraph is mandated as a summary or overview, that same paragraph carries the required opening word: merge the two requirements there and put no summary text anywhere else.
- A paragraph budget is not a reason to under-answer: each paragraph should be a full, substantive paragraph.
