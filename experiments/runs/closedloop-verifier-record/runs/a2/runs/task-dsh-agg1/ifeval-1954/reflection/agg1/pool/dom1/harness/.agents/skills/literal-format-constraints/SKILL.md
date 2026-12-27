---
name: literal-format-constraints
description: Use when TASK.md imposes literal formatting constraints on a written deliverable -- exact paragraph/sentence/word counts, a required first or last word in a numbered paragraph, exact separators, or case/character limits. Covers how literal checkers read the file and a deterministic checker to run before finishing.
---

# Literal format constraints

A format instruction is part of the requested deliverable: it is checked on the file
content as written, not on what the text "meant". Extract every literal constraint
before drafting and satisfy it exactly.

## Extract the constraints (before writing)

Quote each constraint verbatim from TASK.md and record:

- the **count and its unit** ("7 paragraphs", not 7 sentences or 7 lines);
- any **anchor word** and its position ("the last paragraph must start with the word Summary");
- any **separator wording** ("each paragraph separated by two new lines");
- any **length bound** (word count min/max) and **character/case** rule.

If the same wording can be read two ways, pick the reading that matches the literal
words (e.g. "separated by two new lines" = two newline characters = one blank line
between paragraphs, not an extra blank line plus a heading).

## Word anchors are exact tokens

When a constraint says a paragraph must start (or end) with the word `X`, the first
(or last) whitespace-delimited token of that paragraph must be exactly `X`.
Attached punctuation or markup makes it a different token under literal checking:

- `Summary of the uses ...` -- first token `Summary` -- OK
- `Summary: The uses ...` -- first token `Summary:` -- NOT the word `Summary`
- `"Summary" ...`, `**Summary** ...` -- NOT the word `Summary`

Write a natural continuation after the bare word instead of adding a colon
(`Summary of the uses ...`, `Conclusion and outlook ...`).

## Paragraph mechanics

- A paragraph is one non-empty block of text; paragraphs are separated by exactly
  one blank line, i.e. exactly two newline characters `\n\n`.
- Write exactly the requested number of non-empty blocks: no leading blank line, no
  trailing blank line, no triple newline, no markdown headings or `Paragraph 1:`
  labels, and no hard-wrapped blank lines inside a paragraph.
- Save the file with LF line endings (no `\r`); a CRLF splice (`\r\n\r\n`) does not
  split into paragraphs for a literal `\n\n` check.

## Deliverable contract

- The evaluated file contains only the requested response. Do not write the chat
  confirmation, a title, a note about what you did, or your reasoning into it.
- The final chat reply is the short confirmation TASK.md asks for -- separate from
  the file.

## Self-check before finishing

Run the bundled deterministic checker on the deliverable with the parsed arguments:

```
python .agents/skills/literal-format-constraints/scripts/check_format.py answer.md --paragraphs 7 --nth 7 --first-word Summary
```

It prints PASS/FAIL per assertion with the observed value (paragraph count,
first/last token, CR presence, word count) and exits non-zero on any failure. Fix
the file and rerun until it exits 0. If TASK.md has no machine-checkable constraint
from the list above, skip the script and check the constraints by rereading the file.
