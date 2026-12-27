---
name: format-constraints
description: Satisfy literal formatting constraints on a written answer (exact paragraph/sentence/word counts, required first or last word, required separators) and verify the delivered file mechanically before finishing.
---

# Format-constrained answers

Use when TASK.md states literal constraints on the response: a paragraph /
sentence / word count, a required opening or closing word, a required separator,
or similar shape rules.

## Procedure

1. Write the response itself to the exact file TASK.md names (in this workspace,
   `answer.md` at the workspace root). The chat reply is only the short
   confirmation TASK.md asks for -- never the response.
2. Build the text in memory against every counted constraint at once, then write
   it once. Every extra line (a title, a label, a closing note, an empty
   paragraph) counts as content or as a paragraph unless the task asked for it.
3. Before finishing, run the checker on the written file and fix until it passes:

   `python .agents/skills/format-constraints/scripts/check_format.py answer.md --paragraphs 7 --last-first-word Summary`

   Pass one flag per constraint the task states: `--paragraphs N`,
   `--sentences N`, `--words N`, `--first-word W`, `--last-first-word W`,
   `--last-word W`, `--nth-paragraph-first-word N:W`, `--blank-line-separated`.
   A successful write is not evidence; the checker reads the file from disk.

## Exact-literal rules

- A required opening/closing word must be the ENTIRE first/last
  whitespace-delimited token of that paragraph: `Summary: Poppy seeds are ...`
  has first token `Summary:` and does NOT satisfy "must start with the word
  Summary". Write the bare word followed by a space and the rest of the text:
  `Summary Poppy seeds are used in breads, pastries, and fillings.`
- Likewise no markdown decoration on a constrained token: `**Summary**`,
  `# Summary`, `"Summary"` and `Summary,` all change the token. Plain text
  paragraphs only.
- "Separated by two new lines" means exactly one blank line between paragraphs
  (`\n\n`), with LF newlines and no leading/trailing blank lines. A heading or
  list line between paragraphs becomes a paragraph of its own.
- Counts are literal: 7 paragraphs means exactly 7 blank-line-separated blocks
  after the final file is written.
