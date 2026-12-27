---
name: format-constraints
description: Use when TASK.md imposes literal formatting constraints on a written deliverable -- exact paragraph/sentence/word counts, a required first or last word in a specified paragraph, exact separators, or case/character limits. Covers how literal checkers read the file and a deterministic checker to run before finishing.
---

# Format-constrained answers

A format instruction is part of the requested deliverable: it is checked on the
file content as written, not on what the text "meant". Extract every literal
constraint before drafting and satisfy it exactly.

## Extract the constraints (before writing)

Quote each constraint verbatim from TASK.md and record:

- the **count and its unit** ("7 paragraphs", not 7 sentences or 7 lines);
- any **anchor word** and its position ("the last paragraph must start with the word Summary");
- any **separator wording** ("each paragraph separated by two new lines");
- any **length bound** (word count min/max) and **character/case** rule.

If wording can be read two ways, pick the literal reading: "separated by two new
lines" = exactly two newline characters = one blank line (`\n\n`) between
paragraphs, not extra space plus a heading.

## Procedure

1. Write the response itself to the exact file TASK.md names (in this workspace,
   `answer.md` at the workspace root). The chat reply is only the short
   confirmation TASK.md asks for -- never the response. Put nothing else in the
   file: no title, label, closing note, or explanation of what you did.
2. Build the text in memory against every counted constraint at once, then write
   it once. Every extra line (a title, a `Paragraph 1:` label, an empty
   paragraph) counts as content or as a paragraph unless the task asked for it.
3. Before finishing, run the checker on the written file and fix until it passes:

   `python .agents/skills/format-constraints/scripts/check_format.py answer.md --paragraphs 7 --last-first-word Summary`

   Pass one flag per constraint the task states: `--paragraphs N`,
   `--sentences N`, `--words N`, `--first-word W`, `--last-first-word W`,
   `--last-word W`, `--nth-paragraph-first-word N:W`, `--min-words N`,
   `--max-words N`, `--blank-line-separated`. A successful write is not
   evidence; the checker reads the file from disk.

## Exact-literal rules

- A required opening/closing word must be the ENTIRE first/last
  whitespace-delimited token of that paragraph: `Summary: Poppy seeds are ...`
  has first token `Summary:` and does NOT satisfy "must start with the word
  Summary". Write the bare word followed by a space and the rest of the text:
  `Summary of the uses of poppy seeds ...` or `Summary Poppy seeds are ...`.
- Likewise no markdown decoration on a constrained token: `**Summary**`,
  `# Summary`, `"Summary"` and `Summary,` all change the token. Plain text
  paragraphs only.
- Paragraphs are separated by exactly one blank line (`\n\n`), saved with LF
  endings only (no `\r`; a CRLF `\r\n\r\n` does not split on literal `\n\n`),
  with no leading/trailing blank lines and no triple newlines. A heading or list
  line between paragraphs becomes a paragraph of its own.
- Counts are literal: 7 paragraphs means exactly 7 blank-line-separated non-empty
  blocks after the final file is written.
